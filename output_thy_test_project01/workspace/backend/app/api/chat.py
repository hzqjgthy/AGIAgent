from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel
import time
import json

from app.core.database import get_db
from app.core.config import settings
from app.models.conversation import Conversation, Message
from app.models.user import User
from app.api.auth import get_current_user
from app.services.rag.retriever import rag_retriever
from app.services.graph.graph_rag import graph_rag_service
from app.services.llm.chat_service import chat_service
from loguru import logger

router = APIRouter()

class ChatRequest(BaseModel):
    conversation_id: Optional[int] = None
    message: str
    knowledge_base_id: Optional[int] = None
    use_rag: bool = True
    use_graph: bool = True
    stream: bool = False
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 2000

class ChatResponse(BaseModel):
    message_id: int
    content: str
    role: str = 'assistant'
    sources: Optional[List[Dict]] = None
    latency: float

class StreamChunk(BaseModel):
    content: str
    done: bool = False
    sources: Optional[List[Dict]] = None

@router.post('/message', response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """发送消息并获取回复（非流式）"""
    start_time = time.time()
    
    # 获取或创建对话
    conversation = None
    if request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id
        ).first()
        
        if not conversation or conversation.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='对话不存在'
            )
    else:
        # 创建新对话
        conversation = Conversation(
            title=request.message[:50],
            user_id=current_user.id,
            knowledge_base_id=request.knowledge_base_id
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # 保存用户消息
    user_message = Message(
        conversation_id=conversation.id,
        role='user',
        content=request.message
    )
    db.add(user_message)
    db.commit()
    
    # 执行RAG检索
    retrieval_context = []
    graph_context_data = {}
    
    if request.use_rag and request.knowledge_base_id:
        try:
            collection_name = f'kb_{request.knowledge_base_id}'
            # 向量检索
            vector_results = await rag_retriever.similarity_search(
                request.message,
                collection_name,
                k=settings.TOP_K_RETRIEVAL,
                score_threshold=settings.SIMILARITY_THRESHOLD
            )
            retrieval_context = [doc.page_content for doc in vector_results]
            
            # GraphRAG检索
            if request.use_graph:
                graph_context_data = await graph_rag_service.contextual_retrieve(
                    request.message,
                    request.knowledge_base_id
                )
        except Exception as e:
            logger.error(f'Retrieval failed: {e}')
    
    # 获取历史上下文
    history = db.query(Message).filter(
        Message.conversation_id == conversation.id
    ).order_by(Message.created_at.desc()).limit(10).all()
    history_text = '\n'.join([
        f"{msg.role}: {msg.content}" for msg in reversed(history[1:])  # 排除当前用户消息
    ])
    
    # 构建增强上下文
    enhanced_context = build_enhanced_context(
        request.message,
        retrieval_context,
        graph_context_data,
        history_text
    )
    
    # 生成回复
    try:
        response_text = await chat_service.generate_response(
            enhanced_context,
            temperature=request.temperature or 0.7,
            max_tokens=request.max_tokens or 2000
        )
    except Exception as e:
        logger.error(f'Generation failed: {e}')
        response_text = '抱歉，我遇到了一些问题。请稍后再试。'
    
    latency = time.time() - start_time
    
    # 保存助手消息
    assistant_message = Message(
        conversation_id=conversation.id,
        role='assistant',
        content=response_text,
        retrieval_context={'documents': retrieval_context[:5]} if retrieval_context else None,
        graph_context=graph_context_data if graph_context_data else None,
        sources=extract_sources(retrieval_context, graph_context_data),
        latency=latency
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    
    return ChatResponse(
        message_id=assistant_message.id,
        content=response_text,
        sources=assistant_message.sources,
        latency=latency
    )

@router.post('/stream')
async def send_message_stream(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """发送消息并获取流式回复"""
    
    async def generate():
        start_time = time.time()
        
        # 获取或创建对话
        if request.conversation_id:
            conversation = db.query(Conversation).filter(
                Conversation.id == request.conversation_id,
                Conversation.user_id == current_user.id
            ).first()
        else:
            conversation = Conversation(
                title=request.message[:50],
                user_id=current_user.id,
                knowledge_base_id=request.knowledge_base_id
            )
            db.add(conversation)
            db.commit()
            db.refresh(conversation)
        
        # 保存用户消息
        user_message = Message(
            conversation_id=conversation.id,
            role='user',
            content=request.message
        )
        db.add(user_message)
        db.commit()
        
        # RAG检索
        retrieval_context = []
        graph_context_data = {}
        
        if request.use_rag and request.knowledge_base_id:
            try:
                collection_name = f'kb_{request.knowledge_base_id}'
                vector_results = await rag_retriever.similarity_search(
                    request.message,
                    collection_name,
                    k=settings.TOP_K_RETRIEVAL
                )
                retrieval_context = [doc.page_content for doc in vector_results]
                
                if request.use_graph:
                    graph_context_data = await graph_rag_service.contextual_retrieve(
                        request.message,
                        request.knowledge_base_id
                    )
            except Exception as e:
                logger.error(f'Stream retrieval failed: {e}')
        
        # 构建上下文
        enhanced_context = build_enhanced_context(
            request.message,
            retrieval_context,
            graph_context_data,
            ''
        )
        
        # 流式生成
        full_response = ''
        sources = None
        
        async for chunk in chat_service.generate_response_stream(enhanced_context):
            full_response += chunk
            yield f'data: {json.dumps({"content": chunk, "done": False}, ensure_ascii=False)}\n\n'
        
        latency = time.time() - start_time
        
        # 保存完整回复
        assistant_message = Message(
            conversation_id=conversation.id,
            role='assistant',
            content=full_response,
            retrieval_context={'documents': retrieval_context[:5]} if retrieval_context else None,
            graph_context=graph_context_data if graph_context_data else None,
            sources=extract_sources(retrieval_context, graph_context_data),
            latency=latency
        )
        db.add(assistant_message)
        db.commit()
        
        # 发送最终消息
        sources = extract_sources(retrieval_context, graph_context_data)
        yield f'data: {json.dumps({"content": "", "done": True, "sources": sources}, ensure_ascii=False)}\n\n'
    
    return StreamingResponse(generate(), media_type='text/event-stream')

def build_enhanced_context(
    query: str,
    retrieval_context: List[str],
    graph_context: Dict[str, Any],
    history: str
) -> str:
    """构建增强的上下文"""
    context_parts = []
    
    # 添加历史对话
    if history:
        context_parts.append(f'历史对话:\n{history}\n')
    
    # 添加检索上下文
    if retrieval_context:
        context_parts.append('参考文档:\n' + '\n'.join(retrieval_context[:3]))
    
    # 添加图谱上下文
    if graph_context and graph_context.get('context'):
        context_parts.append(f'知识图谱:\n{graph_context["context"]}')
    
    # 构建最终提示
    system_prompt = """你是一个专业的智能客服助手。请基于提供的上下文信息回答用户问题。
如果上下文中没有相关信息，请诚实告知用户。回答要准确、简洁、有礼貌。"""
    
    user_prompt = f'用户问题: {query}'
    
    if context_parts:
        user_prompt = f'上下文信息:\n\n{"\n\n".join(context_parts)}\n\n{user_prompt}'
    
    return f'{system_prompt}\n\n{user_prompt}'

def extract_sources(
    retrieval_context: List[str],
    graph_context: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """提取来源信息"""
    sources = []
    
    # 从检索结果中提取来源
    for i, ctx in enumerate(retrieval_context[:3]):
        sources.append({
            'type': 'document',
            'content': ctx[:200] + '...' if len(ctx) > 200 else ctx,
            'index': i
        })
    
    # 从图谱中提取实体
    if graph_context and graph_context.get('entities'):
        for entity in graph_context['entities'][:5]:
            sources.append({
                'type': 'entity',
                'name': entity.get('name', ''),
                'entity_type': entity.get('type', '')
            })
    
    return sources if sources else None