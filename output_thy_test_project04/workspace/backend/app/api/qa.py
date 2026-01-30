"""
问答API路由
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from ..core.database import get_db
from ..models.user import User
from ..models.conversation import Conversation, Message
from ..services.qa_service import get_qa_service
from .auth import oauth2_scheme, get_auth_service

router = APIRouter(prefix='/qa', tags=['问答'])
qa_service = get_qa_service()
auth_service = get_auth_service()


class QuestionRequest(BaseModel):
    """问题请求模型"""
    question: str
    conversation_id: Optional[int] = None
    use_rag: bool = True
    use_graphrag: bool = True


class MessageResponse(BaseModel):
    """消息响应模型"""
    id: int
    role: str
    content: str
    created_at: datetime
    confidence: Optional[float] = None
    
    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    """会话响应模型"""
    id: int
    title: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class QAResponse(BaseModel):
    """问答响应模型"""
    answer: str
    conversation_id: int
    message_id: int
    confidence: float
    sources: List[dict] = []
    entities: List[dict] = []
    context_used: dict = {}


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """获取当前用户依赖项"""
    user = auth_service.get_current_user(db=db, token=token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='无效的认证凭据'
        )
    return user


@router.post('/ask', response_model=QAResponse)
async def ask_question(
    request: QuestionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    提问并获取回答
    """
    try:
        # 获取或创建会话
        if request.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == request.conversation_id,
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
                title=request.question[:50] + '...' if len(request.question) > 50 else request.question
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        # 获取对话历史
        history = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at).limit(10).all()
        
        conversation_history = [
            {'role': msg.role, 'content': msg.content}
            for msg in history
        ]
        
        # 保存用户消息
        user_message = Message(
            conversation_id=conversation.id,
            role='user',
            content=request.question
        )
        db.add(user_message)
        
        # 调用问答服务
        start_time = datetime.now()
        result = qa_service.answer_question(
            query=request.question,
            conversation_history=conversation_history,
            use_rag=request.use_rag,
            use_graphrag=request.use_graphrag
        )
        response_time = (datetime.now() - start_time).total_seconds()
        
        # 保存助手回复
        assistant_message = Message(
            conversation_id=conversation.id,
            role='assistant',
            content=result['answer'],
            confidence_score=result.get('confidence', 0.0),
            response_time=response_time,
            retrieval_context=str(result.get('sources', [])),
            graph_entities=str(result.get('entities', [])),
            graph_relations=str(result.get('relations', []))
        )
        db.add(assistant_message)
        
        # 更新会话时间
        conversation.updated_at = datetime.now()
        
        db.commit()
        db.refresh(assistant_message)
        
        return QAResponse(
            answer=result['answer'],
            conversation_id=conversation.id,
            message_id=assistant_message.id,
            confidence=result.get('confidence', 0.0),
            sources=result.get('sources', []),
            entities=result.get('entities', []),
            context_used=result.get('context_used', {})
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'问答失败: {str(e)}'
        )


@router.get('/conversations', response_model=List[ConversationResponse])
async def get_conversations(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户的会话列表
    """
    conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.updated_at.desc()).offset(skip).limit(limit).all()
    
    return conversations


@router.get('/conversations/{conversation_id}/messages', response_model=List[MessageResponse])
async def get_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取会话的消息历史
    """
    # 验证会话属于当前用户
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


@router.delete('/conversations/{conversation_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除会话
    """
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
    
    return None


@router.get('/statistics')
async def get_statistics(
    current_user: User = Depends(get_current_user)
):
    """
    获取系统统计信息
    """
    stats = qa_service.get_statistics()
    return stats