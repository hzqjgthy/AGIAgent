"""
聊天和对话API
"""
from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from ..core.database import get_db
from ..models.conversation import Conversation, Message, MessageRole
from ..models.user import User
from ..schemas.conversation import (
    ChatRequest,
    ChatResponse,
    ConversationCreate,
    ConversationResponse,
    MessageResponse
)
from ..api.deps import get_current_active_user
from ..services.rag.rag_service import rag_service
from ..services.graphrag.graphrag_service import graphrag_service
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["聊天"])


@router.post("/query", response_model=ChatResponse)
async def chat_query(
    request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    聊天查询接口
    支持RAG和GraphRAG检索
    """
    try:
        # 获取或创建对话
        if request.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == request.conversation_id,
                Conversation.user_id == current_user.id
            ).first()
            
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="对话不存在"
                )
        else:
            # 创建新对话
            conversation = Conversation(
                user_id=current_user.id,
                title=request.message[:50] + "..." if len(request.message) > 50 else request.message,
                status="active"
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        # 保存用户消息
        user_message = Message(
            conversation_id=conversation.id,
            user_id=current_user.id,
            role=MessageRole.USER,
            content=request.message
        )
        db.add(user_message)
        db.commit()
        
        # 获取对话历史
        messages = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at).limit(10).all()
        
        chat_history = [
            {"role": msg.role, "content": msg.content}
            for msg in messages[:-1]  # 排除刚添加的用户消息
        ]
        
        # 执行检索
        answer = ""
        sources = []
        
        if request.use_rag or request.use_graphrag:
            # RAG检索
            if request.use_rag:
                rag_result = rag_service.query(
                    question=request.message,
                    top_k=5,
                    chat_history=chat_history
                )
                answer = rag_result.get('answer', '')
                sources.extend(rag_result.get('sources', []))
            
            # GraphRAG检索
            if request.use_graphrag:
                graph_result = await graphrag_service.query(
                    question=request.message,
                    chat_history=chat_history
                )
                
                if graph_result.get('entities_found', 0) > 0:
                    if answer:
                        answer += "\n\n" + graph_result.get('answer', '')
                    else:
                        answer = graph_result.get('answer', '')
        
        # 如果没有启用检索，使用默认响应
        if not answer:
            answer = f"您好！我是智能客服助手。您的问题是：{request.message}\n\n请稍后，我们会尽快为您解答。"
        
        # 保存助手消息
        assistant_message = Message(
            conversation_id=conversation.id,
            user_id=current_user.id,
            role=MessageRole.ASSISTANT,
            content=answer
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        
        # 更新对话时间
        conversation.updated_at = datetime.utcnow()
        db.commit()
        
        return ChatResponse(
            conversation_id=conversation.id,
            message_id=assistant_message.id,
            role=MessageRole.ASSISTANT,
            content=answer,
            sources=sources,
            tokens_used=0,
            created_at=assistant_message.created_at
        )
        
    except Exception as e:
        logger.error(f"聊天查询失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"查询失败: {str(e)}"
        )


@router.get("/conversations", response_model=List[ConversationResponse])
async def get_conversations(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取用户的对话列表
    """
    conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.updated_at.desc()).offset(skip).limit(limit).all()
    
    # 添加消息计数
    result = []
    for conv in conversations:
        message_count = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).count()
        
        conv_dict = ConversationResponse.model_validate(conv).model_dump()
        conv_dict['message_count'] = message_count
        result.append(ConversationResponse(**conv_dict))
    
    return result


@router.get("/conversations/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取单个对话详情
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    message_count = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).count()
    
    conv_dict = ConversationResponse.model_validate(conversation).model_dump()
    conv_dict['message_count'] = message_count
    
    return ConversationResponse(**conv_dict)


@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_messages(
    conversation_id: int,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取对话的消息列表
    """
    # 验证对话归属
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.asc()).offset(skip).limit(limit).all()
    
    return messages


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> None:
    """
    删除对话
    """
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    db.delete(conversation)
    db.commit()
    
    logger.info(f"用户 {current_user.username} 删除对话 {conversation_id}")