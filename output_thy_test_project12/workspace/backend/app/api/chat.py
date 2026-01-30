from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime
from ..core.database import get_db
from ..models.user import User
from ..models.conversation import Conversation, Message
from ..api.auth import get_current_user
from ..services.rag.rag_engine import RAGEngine
from ..services.graphrag.graph_engine import GraphRAGEngine
from ..services.llm.llm_service import LLMService

router = APIRouter(prefix='/chat', tags=['聊天'])

# 初始化服务
rag_engine = RAGEngine()
graph_engine = GraphRAGEngine()
llm_service = LLMService()

@router.post('/conversations')
async def create_conversation(
    title: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''创建新对话'''
    import uuid
    session_id = str(uuid.uuid4())
    
    conversation = Conversation(
        user_id=current_user.id,
        title=title or '新对话',
        session_id=session_id,
        status='active'
    )
    
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    
    return {
        'conversation_id': conversation.id,
        'session_id': session_id,
        'title': conversation.title,
        'created_at': conversation.started_at
    }

@router.get('/conversations')
async def get_conversations(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''获取用户的对话列表'''
    conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.last_activity.desc()).offset(skip).limit(limit).all()
    
    return {
        'conversations': [
            {
                'id': conv.id,
                'title': conv.title,
                'status': conv.status,
                'message_count': conv.message_count,
                'created_at': conv.started_at,
                'last_activity': conv.last_activity
            }
            for conv in conversations
        ],
        'total': len(conversations)
    }

@router.get('/conversations/{conversation_id}/messages')
async def get_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''获取对话消息'''
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail='对话不存在')
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at).all()
    
    return {
        'conversation_id': conversation_id,
        'messages': [
            {
                'id': msg.id,
                'role': msg.role,
                'content': msg.content,
                'created_at': msg.created_at,
                'confidence_score': msg.confidence_score,
                'sources': msg.sources_used
            }
            for msg in messages
        ]
    }

@router.post('/conversations/{conversation_id}/message')
async def send_message(
    conversation_id: int,
    request_data: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''发送消息并获取回复'''
    query = request_data.get('message')
    use_rag = request_data.get('use_rag', True)
    knowledge_base_id = request_data.get('knowledge_base_id')
    
    if not query:
        raise HTTPException(status_code=400, detail='消息不能为空')
    
    # 验证对话所有权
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
        content=query
    )
    db.add(user_message)
    
    # 获取对话历史
    history = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.asc()).limit(20).all()
    
    history_dicts = [
        {'role': msg.role, 'content': msg.content}
        for msg in history
    ]
    
    # RAG检索
    rag_context = {}
    if use_rag:
        try:
            # 向量检索
            vector_results = rag_engine.similarity_search(query, k=5)
            rag_context['vector_results'] = vector_results
            
            # GraphRAG检索
            graph_results = graph_engine.graph_search(query)
            rag_context['graph_results'] = graph_results
            rag_context['history'] = history_dicts
            
        except Exception as e:
            print(f'RAG检索失败: {str(e)}')
    
    # 生成回复
    if rag_context:
        result = llm_service.generate_response_with_rag(
            query=query,
            conversation_id=conversation_id,
            rag_context=rag_context
        )
    else:
        result = llm_service.generate_response(
            query=query,
            conversation_id=conversation_id,
            history=history_dicts
        )
    
    # 保存助手回复
    assistant_message = Message(
        conversation_id=conversation_id,
        role='assistant',
        content=result.get('response', ''),
        model_used=result.get('model_used'),
        tokens_used=result.get('tokens_used'),
        confidence_score=result.get('confidence_score'),
        sources_used=str(result.get('sources', []))
    )
    db.add(assistant_message)
    
    # 更新对话统计
    conversation.message_count += 2
    conversation.last_activity = datetime.utcnow()
    if conversation.message_count == 2:
        # 第一次对话，更新标题
        conversation.title = query[:50] + ('...' if len(query) > 50 else '')
    
    db.commit()
    db.refresh(assistant_message)
    
    return {
        'message_id': assistant_message.id,
        'response': result.get('response'),
        'role': 'assistant',
        'created_at': assistant_message.created_at,
        'sources': result.get('sources', []),
        'confidence_score': result.get('confidence_score'),
        'has_context': result.get('has_context', False)
    }

@router.post('/conversations/{conversation_id}/feedback')
async def submit_feedback(
    conversation_id: int,
    message_id: int,
    rating: int,
    comment: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''提交消息反馈'''
    message = db.query(Message).filter(
        Message.id == message_id,
        Message.conversation_id == conversation_id
    ).first()
    
    if not message:
        raise HTTPException(status_code=404, detail='消息不存在')
    
    message.feedback = 1 if rating > 0 else (-1 if rating < 0 else 0)
    message.feedback_comment = comment
    db.commit()
    
    return {'message': '反馈已提交'}

@router.delete('/conversations/{conversation_id}')
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''删除对话'''
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail='对话不存在')
    
    conversation.status = 'deleted'
    db.commit()
    
    return {'message': '对话已删除'}