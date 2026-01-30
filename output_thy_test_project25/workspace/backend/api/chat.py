from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from database import get_db
from models.conversation import Conversation
from models.message import Message, MessageRole
from core.rag.retriever import vector_retriever
from core.graphrag.neo4j_manager import neo4j_manager
from core.llm.llm_manager import llm_manager
from loguru import logger
import json
import uuid

router = APIRouter()

class ChatRequest(BaseModel):
    '''聊天请求模型'''
    query: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    use_rag: bool = True
    use_graph: bool = True

class ChatResponse(BaseModel):
    '''聊天响应模型'''
    response: str
    session_id: str
    sources: List[dict]
    usage: dict

@router.post('/message', response_model=ChatResponse)
async def chat_message(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    '''处理聊天消息'''
    try:
        # 获取或创建会话
        if request.session_id:
            conversation = db.query(Conversation).filter(
                Conversation.session_id == request.session_id
            ).first()
        else:
            conversation = None
        
        if not conversation:
            # 创建新会话
            session_id = str(uuid.uuid4())
            conversation = Conversation(
                session_id=session_id,
                user_id=request.user_id,
                title=request.query[:50]  # 使用第一条消息作为标题
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        else:
            session_id = conversation.session_id
        
        # 保存用户消息
        user_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content=request.query
        )
        db.add(user_message)
        
        # 获取对话历史
        messages = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at).limit(10).all()
        
        conversation_history = [
            {'role': msg.role.value, 'content': msg.content}
            for msg in messages
        ]
        
        # RAG检索
        context = ''
        sources = []
        
        if request.use_rag:
            # 向量检索
            vector_results = await vector_retriever.similarity_search_with_score(
                request.query,
                k=3
            )
            
            for doc, score in vector_results:
                context += f'\n{doc.page_content}\n'
                sources.append({
                    'content': doc.page_content[:200],
                    'score': float(score),
                    'metadata': doc.metadata
                })
        
        if request.use_graph:
            # 图谱检索（简单实现：查找相关实体）
            # 这里可以添加更复杂的图谱遍历逻辑
            graph_results = await neo4j_manager.execute_query(
                'MATCH (n) RETURN n LIMIT 5'
            )
            if graph_results:
                context += '\n[相关知识图谱信息]\n'
                sources.append({
                    'type': 'graph',
                    'count': len(graph_results)
                })
        
        # 生成回复
        response_text = await llm_manager.generate_response(
            query=request.query,
            context=context if request.use_rag else None,
            conversation_history=conversation_history
        )
        
        # 保存助手消息
        assistant_message = Message(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content=response_text,
            sources=json.dumps(sources, ensure_ascii=False)
        )
        db.add(assistant_message)
        
        # 更新会话时间
        db.commit()
        
        logger.info(f'会话 {session_id} 处理成功')
        
        return ChatResponse(
            response=response_text,
            session_id=session_id,
            sources=sources,
            usage={'tokens': len(response_text)}
        )
        
    except Exception as e:
        logger.error(f'聊天处理失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/sessions')
async def list_sessions(db: Session = Depends(get_db)):
    '''获取会话列表'''
    try:
        sessions = db.query(Conversation).order_by(
            Conversation.updated_at.desc()
        ).limit(20).all()
        
        return {
            'total': len(sessions),
            'sessions': [
                {
                    'id': sess.id,
                    'session_id': sess.session_id,
                    'title': sess.title,
                    'created_at': sess.created_at.isoformat(),
                    'message_count': len(sess.messages)
                }
                for sess in sessions
            ]
        }
    except Exception as e:
        logger.error(f'获取会话列表失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/sessions/{session_id}/messages')
async def get_session_messages(session_id: str, db: Session = Depends(get_db)):
    '''获取会话消息'''
    try:
        conversation = db.query(Conversation).filter(
            Conversation.session_id == session_id
        ).first()
        
        if not conversation:
            raise HTTPException(status_code=404, detail='会话不存在')
        
        messages = db.query(Message).filter(
            Message.conversation_id == conversation.id
        ).order_by(Message.created_at).all()
        
        return {
            'session_id': session_id,
            'messages': [
                {
                    'role': msg.role.value,
                    'content': msg.content,
                    'created_at': msg.created_at.isoformat(),
                    'sources': json.loads(msg.sources) if msg.sources else None
                }
                for msg in messages
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取会话消息失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.delete('/sessions/{session_id}')
async def delete_session(session_id: str, db: Session = Depends(get_db)):
    '''删除会话'''
    try:
        conversation = db.query(Conversation).filter(
            Conversation.session_id == session_id
        ).first()
        
        if not conversation:
            raise HTTPException(status_code=404, detail='会话不存在')
        
        db.delete(conversation)
        db.commit()
        
        return {'message': '会话删除成功'}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'删除会话失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))