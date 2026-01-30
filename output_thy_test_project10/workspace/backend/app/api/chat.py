"""
聊天相关API路由
"""
from datetime import datetime
from typing import Any, List
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.database import get_db, User, Conversation, Message
from app.models.schemas import ChatRequest, ChatResponse, MessageResponse, ConversationResponse
from app.utils.auth import get_current_user
from app.services.rag.hybrid_rag import hybrid_rag_service


router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    chat_request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    发送聊天消息并获取AI回复
    """
    try:
        # 获取或创建会话
        conversation_id = chat_request.conversation_id
        
        if conversation_id:
            # 验证会话是否属于当前用户
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == current_user.id
            ).first()
            
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="会话不存在"
                )
            
            # 更新会话时间
            conversation.updated_at = datetime.utcnow()
        else:
            # 创建新会话
            conversation = Conversation(
                user_id=current_user.id,
                title=chat_request.message[:30] + "..." if len(chat_request.message) > 30 else chat_request.message
            )
            db.add(conversation)
            db.flush()
            conversation_id = conversation.id
        
        # 保存用户消息
        user_message = Message(
            conversation_id=conversation_id,
            role="user",
            content=chat_request.message
        )
        db.add(user_message)
        
        # 获取历史消息（用于上下文）
        history_messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at.desc()).limit(10).all()
        history_messages.reverse()
        
        # 执行RAG检索和生成
        rag_result = await hybrid_rag_service.search_and_generate(
            query=chat_request.message,
            use_rag=chat_request.use_rag,
            rag_type=chat_request.rag_type,
            conversation_history=[{"role": msg.role, "content": msg.content} for msg in history_messages]
        )
        
        # 保存助手消息
        assistant_message = Message(
            conversation_id=conversation_id,
            role="assistant",
            content=rag_result["answer"],
            rag_type=chat_request.rag_type if chat_request.use_rag else None,
            sources=rag_result.get("sources", []),
            confidence_score=rag_result.get("confidence_score")
        )
        db.add(assistant_message)
        
        db.commit()
        db.refresh(user_message)
        db.refresh(assistant_message)
        
        return ChatResponse(
            answer=rag_result["answer"],
            sources=rag_result.get("sources", []),
            confidence_score=rag_result.get("confidence_score"),
            rag_type=chat_request.rag_type if chat_request.use_rag else None,
            conversation_id=conversation_id,
            message_id=assistant_message.id
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"处理聊天消息时出错: {str(e)}"
        )


@router.get("/conversations", response_model=List[ConversationResponse])
async def get_conversations(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取用户的所有会话列表
    """
    conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.updated_at.desc()).offset(skip).limit(limit).all()
    
    # 为每个会话添加消息计数
    result = []
    for conv in conversations:
        message_count = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).count()
        
        result.append(ConversationResponse(
            id=conv.id,
            title=conv.title,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=message_count
        ))
    
    return result


@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取指定会话的所有消息
    """
    # 验证会话是否属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在"
        )
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.asc()).all()
    
    return messages


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    删除指定会话及其所有消息
    """
    # 验证会话是否属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="会话不存在"
        )
    
    # 删除会话（级联删除消息）
    db.delete(conversation)
    db.commit()
    
    return None


@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    title: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    创建新会话
    """
    conversation = Conversation(
        user_id=current_user.id,
        title=title
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    
    return ConversationResponse(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        message_count=0
    )