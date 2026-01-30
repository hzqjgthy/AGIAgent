from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from app.models.database import get_db
from app.models.models import Conversation, Message
from app.services.rag.rag_service import rag_service
from app.services.graphrag.graph_service import graph_service
from loguru import logger
from datetime import datetime

router = APIRouter(prefix='/chat', tags=['聊天'])


class ChatRequest(BaseModel):
    message: str
    conversation_id: int = None
    use_rag: bool = True
    use_graph: bool = True
    collection_name: str = 'default'


class ChatResponse(BaseModel):
    answer: str
    conversation_id: int
    message_id: int
    sources: List[dict] = []


@router.post('/send', response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    user_id: int = 1,  # TODO: 从JWT token获取
    db: Session = Depends(get_db)
):
    """发送消息并获取回复"""
    try:
        # 1. 创建或获取对话
        if not request.conversation_id:
            conversation = Conversation(
                user_id=user_id,
                title=request.message[:50] + '...' if len(request.message) > 50 else request.message
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
            conversation_id = conversation.id
        else:
            conversation_id = request.conversation_id
        
        # 2. 保存用户消息
        user_message = Message(
            conversation_id=conversation_id,
            role='user',
            content=request.message
        )
        db.add(user_message)
        db.commit()
        db.refresh(user_message)
        
        # 3. 获取AI回复
        answer = ''
        sources = []
        
        if request.use_rag and request.use_graph:
            # 组合RAG和GraphRAG
            # 先进行向量检索
            rag_result = await rag_service.answer_question(
                question=request.message,
                collection_name=request.collection_name
            )
            
            # 再进行图谱检索
            graph_contexts = graph_service.graph_rag_search(request.message)
            
            # 组合上下文生成最终回答
            if rag_result['answer']:
                answer = rag_result['answer']
                sources = rag_result['sources']
            
            # 如果图谱有额外信息，添加到回答中
            if graph_contexts:
                graph_info = '\n\n相关实体关系:\n'
                for ctx in graph_contexts:
                    if ctx.get('relations'):
                        for rel in ctx['relations'][:3]:
                            graph_info += f"- {rel['source']} {rel['type']} {rel['target']}\n'
                answer += graph_info
                
        elif request.use_rag:
            # 仅使用RAG
            rag_result = await rag_service.answer_question(
                question=request.message,
                collection_name=request.collection_name
            )
            answer = rag_result['answer']
            sources = rag_result['sources']
            
        elif request.use_graph:
            # 仅使用GraphRAG
            graph_contexts = graph_service.graph_rag_search(request.message)
            if graph_contexts:
                answer = '基于知识图谱的查询结果:\n\n'
                for ctx in graph_contexts:
                    if ctx.get('relations'):
                        for rel in ctx['relations']:
                            answer += f"- {rel['source']} {rel['type']} {rel['target']}\n"
            else:
                answer = '未在知识图谱中找到相关信息'
        else:
            # 直接使用LLM
            from app.services.llm.llm_service import llm_service
            answer = await llm_service.generate_response(request.message)
        
        # 4. 保存助手回复
        assistant_message = Message(
            conversation_id=conversation_id,
            role='assistant',
            content=answer,
            sources=str(sources) if sources else None
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        
        logger.info(f'对话完成: conversation_id={conversation_id}')
        
        return ChatResponse(
            answer=answer,
            conversation_id=conversation_id,
            message_id=assistant_message.id,
            sources=sources
        )
        
    except Exception as e:
        logger.error(f'发送消息失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))


@router.get('/conversations')
async def get_conversations(
    user_id: int = 1,
    db: Session = Depends(get_db)
):
    """获取用户的所有对话"""
    try:
        conversations = db.query(Conversation).filter(
            Conversation.user_id == user_id
        ).order_by(Conversation.updated_at.desc()).all()
        
        return {
            'conversations': [
                {
                    'id': conv.id,
                    'title': conv.title,
                    'created_at': conv.created_at.isoformat(),
                    'updated_at': conv.updated_at.isoformat()
                }
                for conv in conversations
            ]
        }
    except Exception as e:
        logger.error(f'获取对话列表失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))


@router.get('/conversations/{conversation_id}/messages')
async def get_messages(
    conversation_id: int,
    user_id: int = 1,
    db: Session = Depends(get_db)
):
    """获取对话的消息历史"""
    try:
        # 验证对话所有权
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id
        ).first()
        
        if not conversation:
            raise HTTPException(status_code=404, detail='对话不存在')
        
        messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.created_at).all()
        
        return {
            'messages': [
                {
                    'id': msg.id,
                    'role': msg.role,
                    'content': msg.content,
                    'sources': eval(msg.sources) if msg.sources else None,
                    'created_at': msg.created_at.isoformat()
                }
                for msg in messages
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取消息历史失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))


@router.delete('/conversations/{conversation_id}')
async def delete_conversation(
    conversation_id: int,
    user_id: int = 1,
    db: Session = Depends(get_db)
):
    """删除对话"""
    try:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id
        ).first()
        
        if not conversation:
            raise HTTPException(status_code=404, detail='对话不存在')
        
        db.delete(conversation)
        db.commit()
        
        return {'message': '对话已删除'}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'删除对话失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))