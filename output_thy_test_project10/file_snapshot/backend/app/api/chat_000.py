from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from app.models.database import get_db, User, Conversation, Message
from app.models.schemas import ChatRequest, ChatResponse, ConversationResponse, MessageResponse
from app.services.rag.hybrid_rag import hybrid_rag_service
from app.utils.auth import get_current_active_user

router = APIRouter()

@router.post('/chat', response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """处理用户聊天请求"""
    try:
        # 获取或创建会话
        conversation_id = request.conversation_id
        
        if conversation_id:
            # 验证会话是否属于当前用户
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == current_user.id
            ).first()
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail='会话不存在'
                )
        else:
            # 创建新会话
            conversation = Conversation(
                user_id=current_user.id,
                title=request.message[:50]  # 使用消息前50字作为标题
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            conversation_id = conversation.id
        
        # 保存用户消息
        user_message = Message(
            conversation_id=conversation_id,
            role='user',
            content=request.message
        )
        db.add(user_message)
        db.commit()
        
        # 获取对话历史
        messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at).limit(10).all()
        
        conversation_history = [
            {'role': msg.role, 'content': msg.content}
            for msg in messages[:-1]  # 排除刚添加的用户消息
        ]
        
        # 执行RAG搜索
        if request.use_rag:
            search_results = hybrid_rag_service.search(
                query=request.message,
                top_k=5,
                rag_type=request.rag_type
            )
        else:
            search_results = {'sources': [], 'combined_context': '', 'rag_type': 'none'}
        
        # 生成回答
        if request.use_rag and search_results['sources']:
            assistant_message_content = hybrid_rag_service.generate_response(
                query=request.message,
                search_results=search_results,
                conversation_history=conversation_history
            )
            confidence_score = hybrid_rag_service.get_confidence_score(search_results)
            sources = search_results['sources']
            rag_type = search_results['rag_type']
        else:
            # 不使用RAG，直接返回提示
            assistant_message_content = '抱歉，当前RAG功能未启用。请联系管理员配置知识库。'
            confidence_score = 0
            sources = []
            rag_type = 'none'
        
        # 保存助手消息
        assistant_message = Message(
            conversation_id=conversation_id,
            role='assistant',
            content=assistant_message_content,
            sources=str(sources),
            rag_type=rag_type,
            confidence_score=confidence_score
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        
        # 更新会话时间
        conversation.updated_at = datetime.utcnow()
        db.commit()
        
        return ChatResponse(
            message=assistant_message_content,
            conversation_id=conversation_id,
            message_id=assistant_message.id,
            sources=sources,
            rag_type=rag_type,
            confidence_score=confidence_score
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'处理聊天请求失败: {str(e)}'
        )

@router.get('/conversations', response_model=List[ConversationResponse])
async def get_conversations(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取用户的会话列表"""
    conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.updated_at.desc()).offset(skip).limit(limit).all()
    
    return conversations

@router.get('/conversations/{conversation_id}', response_model=ConversationResponse)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取特定会话"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='会话不存在'
        )
    
    return conversation

@router.get('/conversations/{conversation_id}/messages', response_model=List[MessageResponse])
async def get_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取会话的消息历史"""
    # 验证会话权限
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='会话不存在'
        )
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at).all()
    
    return messages

@router.delete('/conversations/{conversation_id}')
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除会话"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='会话不存在'
        )
    
    db.delete(conversation)
    db.commit()
    
    return {'message': '会话已删除'}