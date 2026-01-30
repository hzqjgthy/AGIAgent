from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from backend.app.models.database import get_db
from backend.app.models.models import User, Conversation, Message
from backend.app.services.rag.rag_service import rag_service
from backend.app.services.graph.graphrag_service import graphrag_service
from pydantic import BaseModel, Field

router = APIRouter()

# Pydantic模型
class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)
    conversation_id: int = None
    use_hybrid_search: bool = True  # 是否使用混合搜索（RAG+GraphRAG）

class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime
    metadata: dict = None

class ConversationCreate(BaseModel):
    title: str = Field(None, max_length=200)

class ConversationResponse(BaseModel):
    id: int
    title: str
    status: str
    created_at: datetime
    updated_at: datetime
    messages: List[MessageResponse] = []

@router.post('/conversations', response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conversation: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """创建新对话"""
    try:
        db_conversation = Conversation(
            user_id=current_user.id,
            title=conversation.title or '新对话'
        )
        db.add(db_conversation)
        db.commit()
        db.refresh(db_conversation)
        return db_conversation
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f'创建对话失败: {str(e)}')

@router.get('/conversations', response_model=List[ConversationResponse])
async def get_conversations(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取用户的所有对话"""
    conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.updated_at.desc()).offset(skip).limit(limit).all()
    return conversations

@router.get('/conversations/{conversation_id}', response_model=ConversationResponse)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取特定对话的详情"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail='对话不存在')
    
    return conversation

@router.post('/messages', response_model=MessageResponse)
async def send_message(
    message: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """发送消息并获取AI回复"""
    try:
        # 获取或创建对话
        conversation_id = message.conversation_id
        if not conversation_id:
            # 创建新对话
            conversation = Conversation(
                user_id=current_user.id,
                title=message.content[:50] + '...' if len(message.content) > 50 else message.content
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            conversation_id = conversation.id
        else:
            conversation = db.query(Conversation).filter(
                Conversation.id == conversation_id,
                Conversation.user_id == current_user.id
            ).first()
            if not conversation:
                raise HTTPException(status_code=404, detail='对话不存在')
        
        # 保存用户消息
        user_message = Message(
            conversation_id=conversation_id,
            role='user',
            content=message.content
        )
        db.add(user_message)
        db.commit()
        db.refresh(user_message)
        
        # 获取对话历史
        history = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at.asc()).limit(10).all()
        
        conversation_history = [
            {'role': msg.role, 'content': msg.content}
            for msg in history[:-1]  # 排除刚添加的消息
        ]
        
        # 使用RAG检索相关文档
        rag_results = await rag_service.similarity_search_with_score(
            message.content, 
            k=5
        )
        
        # 如果启用混合搜索，结合GraphRAG
        if message.use_hybrid_search:
            enhanced_results = await graphrag_service.hybrid_search(
                message.content,
                rag_results
            )
            context_docs = enhanced_results
        else:
            context_docs = rag_results
        
        # 生成AI回复
        ai_response = await rag_service.generate_answer(
            message.content,
            context_docs,
            conversation_history
        )
        
        # 保存AI回复
        assistant_message = Message(
            conversation_id=conversation_id,
            role='assistant',
            content=ai_response,
            metadata={
                'retrieved_docs': [{'content': doc['content'][:100]} for doc in context_docs[:3]]
            }
        )
        db.add(assistant_message)
        
        # 更新对话的更新时间
        conversation.updated_at = datetime.now()
        db.commit()
        db.refresh(assistant_message)
        
        return assistant_message
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f'发送消息失败: {str(e)}')

@router.get('/conversations/{conversation_id}/messages', response_model=List[MessageResponse])
async def get_messages(
    conversation_id: int,
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取对话的所有消息"""
    # 验证对话属于当前用户
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail='对话不存在')
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.asc()).offset(skip).limit(limit).all()
    
    return messages

@router.delete('/conversations/{conversation_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除对话"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail='对话不存在')
    
    db.delete(conversation)
    db.commit()
    return None

# 依赖项：获取当前用户（简化版，实际需要JWT认证）
async def get_current_user():
    """获取当前登录用户（简化版）"""
    # 实际应该从JWT token中解析用户信息
    # 这里返回一个默认用户用于演示
    return User(id=1, username='demo', email='demo@example.com')