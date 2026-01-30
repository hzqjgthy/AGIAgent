"""
聊天对话API路由
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from pydantic import BaseModel

from app.db.database import get_db
from app.models.models import Conversation, Message, QueryLog
from app.services.rag.rag_service import rag_service
from app.services.graph.graphrag_service import graphrag_service
from app.services.llm.llm_service import llm_service

router = APIRouter(prefix='/api/chat', tags=['聊天'])


class MessageRequest(BaseModel):
    """消息请求模型"""
    conversation_id: int
    content: str
    use_rag: bool = True
    use_graph: bool = True


class MessageResponse(BaseModel):
    """消息响应模型"""
    id: int
    conversation_id: int
    role: str
    content: str
    created_at: datetime
    metadata: dict = None


@router.post('/message', response_model=MessageResponse)
async def send_message(
    request: MessageRequest,
    db: Session = Depends(get_db)
):
    """
    发送消息并获取回复
    
    集成RAG和GraphRAG进行智能回复
    """
    try:
        # 保存用户消息
        user_message = Message(
            conversation_id=request.conversation_id,
            role='user',
            content=request.content
        )
        db.add(user_message)
        db.commit()
        db.refresh(user_message)
        
        # 获取对话历史
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id
        ).first()
        
        if not conversation:
            raise HTTPException(status_code=404, detail='对话不存在')
        
        messages = db.query(Message).filter(
            Message.conversation_id == request.conversation_id
        ).order_by(Message.created_at).all()
        
        conversation_history = [
            {'role': msg.role, 'content': msg.content}
            for msg in messages
        ]
        
        # RAG检索
        rag_docs = []
        if request.use_rag:
            try:
                rag_docs = rag_service.search(
                    query=request.content,
                    top_k=5
                )
            except Exception as e:
                print(f'RAG检索失败: {str(e)}')
        
        # GraphRAG检索
        graph_data = None
        if request.use_graph:
            try:
                # 提取关键词并检索图谱
                keywords = llm_service.extract_keywords(request.content, top_k=3)
                if keywords:
                    graph_results = []
                    for keyword in keywords[:2]:
                        results = graphrag_service.search_by_entity(keyword, depth=2)
                        graph_results.extend(results)
                    
                    if graph_results:
                        graph_data = {
                            'entities': graph_results,
                            'relations': []
                        }
            except Exception as e:
                print(f'GraphRAG检索失败: {str(e)}')
        
        # 生成回复
        if request.use_rag and request.use_graph:
            response_content = llm_service.generate_hybrid_response(
                query=request.content,
                rag_docs=rag_docs,
                graph_data=graph_data,
                conversation_history=conversation_history
            )
            retrieval_method = 'hybrid'
        elif request.use_rag:
            response_content = llm_service.generate_rag_response(
                query=request.content,
                context_docs=rag_docs,
                conversation_history=conversation_history
            )
            retrieval_method = 'rag'
        else:
            # 纯LLM对话
            messages_with_system = [
                {'role': 'system', 'content': '你是一个专业的客服助手。'},
                *conversation_history[-10:]
            ]
            response_content = llm_service.generate_response(messages_with_system)
            retrieval_method = 'llm'
        
        # 保存助手回复
        assistant_message = Message(
            conversation_id=request.conversation_id,
            role='assistant',
            content=response_content,
            metadata={
                'retrieval_method': retrieval_method,
                'rag_doc_count': len(rag_docs),
                'has_graph_data': graph_data is not None
            }
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        
        # 记录查询日志
        query_log = QueryLog(
            user_id=conversation.user_id,
            conversation_id=request.conversation_id,
            query=request.content,
            response=response_content,
            retrieval_method=retrieval_method,
            retrieved_docs={'rag_docs': len(rag_docs)}
        )
        db.add(query_log)
        db.commit()
        
        return assistant_message
        
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f'处理消息失败: {str(e)}')


@router.get('/conversations/{conversation_id}/messages', response_model=List[MessageResponse])
async def get_messages(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """获取对话的所有消息"""
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at).all()
    return messages


@router.post('/conversations')
async def create_conversation(
    user_id: int,
    title: str = '新对话',
    db: Session = Depends(get_db)
):
    """创建新对话"""
    conversation = Conversation(
        user_id=user_id,
        title=title
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@router.get('/conversations/{conversation_id}')
async def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    """获取对话详情"""
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id
    ).first()
    
    if not conversation:
        raise HTTPException(status_code=404, detail='对话不存在')
    
    return conversation


@router.get('/users/{user_id}/conversations')
async def get_user_conversations(
    user_id: int,
    db: Session = Depends(get_db)
):
    """获取用户的所有对话"""
    conversations = db.query(Conversation).filter(
        Conversation.user_id == user_id
    ).order_by(Conversation.updated_at.desc()).all()
    return conversations