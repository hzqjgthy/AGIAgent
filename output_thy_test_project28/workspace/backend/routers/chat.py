from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import httpx
import asyncio

from database import get_db
from models import User, ChatSession, Message
from schemas import ChatRequest, ChatResponse, ChatSessionResponse, MessageResponse
from utils import get_current_active_user, generate_session_id, calculate_confidence_score, format_sources
from config import settings

router = APIRouter()


@router.post('/start', response_model=ChatSessionResponse)
async def start_chat_session(
    title: Optional[str] = '新对话',
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """创建新的聊天会话"""
    session_id = generate_session_id()
    
    chat_session = ChatSession(
        session_id=session_id,
        user_id=current_user.id,
        title=title
    )
    
    db.add(chat_session)
    db.commit()
    db.refresh(chat_session)
    
    return chat_session


@router.post('/send', response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """发送消息并获取回复"""
    
    # 获取或创建会话
    session = db.query(ChatSession).filter(
        ChatSession.session_id == request.session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        session = ChatSession(
            session_id=request.session_id,
            user_id=current_user.id,
            title=request.message[:50]
        )
        db.add(session)
        db.commit()
        db.refresh(session)
    
    # 保存用户消息
    user_message = Message(
        session_id=request.session_id,
        user_id=current_user.id,
        role='user',
        content=request.message
    )
    db.add(user_message)
    
    # 获取会话历史
    session_messages = db.query(Message).filter(
        Message.session_id == request.session_id
    ).order_by(Message.created_at).limit(settings.MAX_CONTEXT_LENGTH).all()
    
    # 准备上下文
    context = [{'role': msg.role, 'content': msg.content} for msg in session_messages]
    
    # 调用RAG服务
    rag_response = None
    sources = []
    confidence = 0.0
    
    if request.use_rag:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                rag_response = await client.post(
                    f'http://rag-service:8000/api/v1/rag/query',
                    json={'query': request.message, 'top_k': settings.TOP_K_RESULTS}
                )
                if rag_response.status_code == 200:
                    rag_data = rag_response.json()
                    sources = format_sources(rag_data.get('results', []))
                    confidence = calculate_confidence_score(rag_data.get('results', []))
        except Exception as e:
            print(f'RAG服务调用失败: {e}')
    
    # 调用GraphRAG服务
    graph_context = ''
    if request.use_graph_rag:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                graph_response = await client.post(
                    f'http://graph-rag-service:8000/api/v1/graph/query',
                    json={'query': request.message, 'max_depth': 2, 'limit': 5}
                )
                if graph_response.status_code == 200:
                    graph_data = graph_response.json()
                    if graph_data.get('nodes'):
                        graph_context = f'\n知识图谱上下文: {len(graph_data["nodes"])}个相关实体'
        except Exception as e:
            print(f'GraphRAG服务调用失败: {e}')
    
    # 生成回复（这里简化处理，实际应该调用LLM）
    assistant_message_content = await generate_assistant_response(
        request.message,
        context,
        sources,
        graph_context
    )
    
    # 保存助手消息
    assistant_message = Message(
        session_id=request.session_id,
        user_id=current_user.id,
        role='assistant',
        content=assistant_message_content,
        metadata={
            'sources': sources,
            'confidence': confidence,
            'rag_used': request.use_rag,
            'graph_rag_used': request.use_graph_rag
        }
    )
    db.add(assistant_message)
    
    # 更新会话时间
    session.updated_at = datetime.utcnow()
    db.commit()
    
    return ChatResponse(
        message=assistant_message_content,
        session_id=request.session_id,
        sources=sources,
        confidence=confidence,
        metadata={
            'rag_used': request.use_rag,
            'graph_rag_used': request.use_graph_rag
        }
    )


async def generate_assistant_response(
    user_message: str,
    context: list,
    sources: list,
    graph_context: str
) -> str:
    """生成助手回复"""
    # 这里应该调用实际的LLM服务
    # 为了演示，我们返回一个模拟的回复
    
    response = f'感谢您的提问！{graph_context}'
    
    if sources:
        response += f'\n\n我找到了{len(sources)}个相关信息:'
        for i, source in enumerate(sources[:3], 1):
            response += f'\n{i}. {source["title"]}'
    
    response += '\n\n这是一个模拟的回复。在实际部署中，这里会调用LLM服务生成更智能的回答。'
    
    return response


@router.get('/sessions', response_model=List[ChatSessionResponse])
async def get_chat_sessions(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取用户的所有聊天会话"""
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).order_by(ChatSession.updated_at.desc()).offset(skip).limit(limit).all()
    
    # 添加消息计数
    for session in sessions:
        message_count = db.query(Message).filter(
            Message.session_id == session.session_id
        ).count()
        session.message_count = message_count
    
    return sessions


@router.get('/sessions/{session_id}/messages', response_model=List[MessageResponse])
async def get_session_messages(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取会话的所有消息"""
    # 验证会话属于当前用户
    session = db.query(ChatSession).filter(
        ChatSession.session_id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='会话不存在'
        )
    
    messages = db.query(Message).filter(
        Message.session_id == session_id
    ).order_by(Message.created_at.asc()).all()
    
    return messages


@router.delete('/sessions/{session_id}')
async def delete_chat_session(
    session_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除聊天会话"""
    session = db.query(ChatSession).filter(
        ChatSession.session_id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='会话不存在'
        )
    
    db.delete(session)
    db.commit()
    
    return {'message': '会话已删除'}