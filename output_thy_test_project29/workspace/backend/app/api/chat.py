from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
from app.services.llm.chat_engine import ChatEngine, AnalyticsService
from app.models.database import get_db, Message, Conversation
from sqlalchemy.orm import Session
from datetime import datetime
import time
import json

router = APIRouter(prefix='/chat', tags=['chat'])

class ChatRequest(BaseModel):
    query: str
    conversation_id: Optional[int] = None
    use_rag: bool = True
    use_graph: bool = True

class ChatResponse(BaseModel):
    answer: str
    conversation_id: int
    message_id: int
    sources: List[Dict] = []

class MessageHistory(BaseModel):
    role: str
    content: str

# 全局聊天引擎实例
chat_engine = ChatEngine()
analytics_service = AnalyticsService()

@router.post('/stream')
async def chat_stream(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """流式聊天回复"""
    start_time = time.time()
    
    # 获取或创建对话
    conversation = None
    if request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id
        ).first()
    
    if not conversation:
        conversation = Conversation(
            user_id=1,  # 默认用户，实际应该从认证中获取
            title=request.query[:50]
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # 保存用户消息
    user_message = Message(
        conversation_id=conversation.id,
        role='user',
        content=request.query
    )
    db.add(user_message)
    db.commit()
    
    # 获取对话历史
    messages = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at).all()
    
    conversation_history = [
        {'role': msg.role, 'content': msg.content}
        for msg in messages[:-1]  # 排除刚添加的用户消息
    ]
    
    async def generate():
        full_response = ''
        
        try:
            async for chunk in chat_engine.chat(
                request.query,
                conversation_history,
                request.use_rag,
                request.use_graph
            ):
                full_response += chunk
                yield f'data: {json.dumps({"content": chunk}, ensure_ascii=False)}\n\n'
            
            # 保存助手回复
            assistant_message = Message(
                conversation_id=conversation.id,
                role='assistant',
                content=full_response,
                metadata={'use_rag': request.use_rag, 'use_graph': request.use_graph}
            )
            db.add(assistant_message)
            db.commit()
            
            # 记录分析数据
            response_time = time.time() - start_time
            analytics_service.log_query(
                request.query,
                True,
                response_time,
                request.use_rag,
                request.use_graph
            )
            
            # 发送完成信号
            yield f'data: {json.dumps({"done": True, "message_id": assistant_message.id}, ensure_ascii=False)}\n\n'
            
        except Exception as e:
            yield f'data: {json.dumps({"error": str(e)}, ensure_ascii=False)}\n\n'
            analytics_service.log_query(
                request.query,
                False,
                time.time() - start_time,
                request.use_rag,
                request.use_graph
            )
    
    return StreamingResponse(
        generate(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'Access-Control-Allow-Origin': '*'
        }
    )

@router.post('/message', response_model=ChatResponse)
async def chat_message(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """普通聊天回复（非流式）"""
    start_time = time.time()
    
    # 获取或创建对话
    conversation = None
    if request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id
        ).first()
    
    if not conversation:
        conversation = Conversation(
            user_id=1,
            title=request.query[:50]
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # 保存用户消息
    user_message = Message(
        conversation_id=conversation.id,
        role='user',
        content=request.query
    )
    db.add(user_message)
    db.commit()
    
    # 获取对话历史
    messages = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at).all()
    
    conversation_history = [
        {'role': msg.role, 'content': msg.content}
        for msg in messages[:-1]
    ]
    
    try:
        # 生成回复
        result = await chat_engine.get_answer(
            request.query,
            conversation_history,
            request.use_rag,
            request.use_graph
        )
        
        # 保存助手回复
        assistant_message = Message(
            conversation_id=conversation.id,
            role='assistant',
            content=result['answer'],
            metadata={'sources': result['sources']}
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        
        # 记录分析数据
        response_time = time.time() - start_time
        analytics_service.log_query(
            request.query,
            True,
            response_time,
            request.use_rag,
            request.use_graph
        )
        
        return ChatResponse(
            answer=result['answer'],
            conversation_id=conversation.id,
            message_id=assistant_message.id,
            sources=result['sources']
        )
        
    except Exception as e:
        analytics_service.log_query(
            request.query,
            False,
            time.time() - start_time,
            request.use_rag,
            request.use_graph
        )
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/conversations')
async def get_conversations(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """获取对话列表"""
    conversations = db.query(Conversation).order_by(
        Conversation.updated_at.desc()
    ).offset(skip).limit(limit).all()
    
    return {
        'conversations': [
            {
                'id': conv.id,
                'title': conv.title,
                'created_at': conv.created_at.isoformat(),
                'updated_at': conv.updated_at.isoformat(),
                'message_count': len(conv.messages)
            }
            for conv in conversations
        ]
    }

@router.get('/conversations/{conversation_id}/messages')
async def get_conversation_messages(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """获取对话消息"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail='对话不存在')
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at).all()
    
    return {
        'conversation_id': conversation_id,
        'title': conversation.title,
        'messages': [
            {
                'id': msg.id,
                'role': msg.role,
                'content': msg.content,
                'created_at': msg.created_at.isoformat(),
                'metadata': msg.metadata
            }
            for msg in messages
        ]
    }

@router.delete('/conversations/{conversation_id}')
async def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """删除对话"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail='对话不存在')
    
    db.delete(conversation)
    db.commit()
    
    return {'message': '对话已删除'}

@router.get('/analytics')
async def get_analytics():
    """获取分析数据"""
    return analytics_service.get_statistics()

@router.post('/feedback/{message_id}')
async def submit_feedback(
    message_id: int,
    rating: int,
    comment: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """提交反馈"""
    message = db.query(Message).filter(Message.id == message_id).first()
    
    if not message:
        raise HTTPException(status_code=404, detail='消息不存在')
    
    from app.models.database import Feedback
    feedback = Feedback(
        message_id=message_id,
        rating=rating,
        comment=comment,
        is_helpful=rating >= 4
    )
    db.add(feedback)
    db.commit()
    
    return {'message': '反馈已提交'}