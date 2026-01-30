'''
聊天API路由
'''
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from loguru import logger

from database import get_db
from models import User, Conversation, Message, KnowledgeBase
from schemas import ChatRequest, ChatResponse, ConversationCreate, ConversationResponse, MessageResponse
from api.auth import get_current_active_user
from config import settings
import time

router = APIRouter()

# 获取全局服务实例（在main.py中初始化）
rag_service = None
graphrag_service = None

async def get_services():
    '''获取服务实例'''
    global rag_service, graphrag_service
    if rag_service is None or graphrag_service is None:
        from main import rag_service as rag, graphrag_service as graph
        rag_service = rag
        graphrag_service = graph
    return rag_service, graphrag_service

@router.post('/conversations', response_model=ConversationResponse)
async def create_conversation(
    conversation: ConversationCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''创建新对话'''
    new_conversation = Conversation(
        user_id=current_user.id,
        title=conversation.title or '新对话'
    )
    
    db.add(new_conversation)
    db.commit()
    db.refresh(new_conversation)
    
    logger.info(f'用户 {current_user.username} 创建新对话: {new_conversation.id}')
    return new_conversation

@router.get('/conversations', response_model=List[ConversationResponse])
async def get_conversations(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''获取用户对话列表'''
    conversations = db.query(Conversation).filter(
        Conversation.user_id == current_user.id
    ).order_by(Conversation.created_at.desc()).offset(skip).limit(limit).all()
    
    # 添加消息计数
    for conv in conversations:
        conv.message_count = db.query(Message).filter(
            Message.conversation_id == conv.id
        ).count()
    
    return conversations

@router.get('/conversations/{conversation_id}', response_model=ConversationResponse)
async def get_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''获取对话详情'''
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='对话不存在'
        )
    
    conversation.message_count = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).count()
    
    return conversation

@router.get('/conversations/{conversation_id}/messages', response_model=List[MessageResponse])
async def get_messages(
    conversation_id: int,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''获取对话消息历史'''
    # 验证对话所有权
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='对话不存在'
        )
    
    messages = db.query(Message).filter(
        Message.conversation_id == conversation_id
    ).order_by(Message.created_at.asc()).offset(skip).limit(limit).all()
    
    return messages

@router.post('/chat', response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''智能对话接口'''
    start_time = time.time()
    
    # 获取服务实例
    rag, graph = await get_services()
    
    # 创建或获取对话
    if request.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == request.conversation_id,
            Conversation.user_id == current_user.id
        ).first()
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='对话不存在'
            )
    else:
        # 创建新对话
        conversation = Conversation(
            user_id=current_user.id,
            title=request.query[:50] + '...' if len(request.query) > 50 else request.query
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
    
    # 准备响应数据
    sources = []
    graph_context = None
    context_text = []
    
    try:
        # 使用RAG检索
        if request.use_rag:
            knowledge_bases = []
            if request.knowledge_base_ids:
                knowledge_bases = db.query(KnowledgeBase).filter(
                    KnowledgeBase.id.in_(request.knowledge_base_ids),
                    KnowledgeBase.is_active == True
                ).all()
            else:
                # 获取所有活跃知识库
                knowledge_bases = db.query(KnowledgeBase).filter(
                    KnowledgeBase.is_active == True
                ).all()
            
            for kb in knowledge_bases:
                collection_name = f'kb_{kb.id}'
                try:
                    results = await rag.search(request.query, collection_name, top_k=3)
                    sources.extend(results)
                    context_text.extend([r['content'] for r in results])
                except Exception as e:
                    logger.warning(f'知识库 {kb.id} 搜索失败: {str(e)}')
        
        # 使用GraphRAG
        if request.use_graph:
            try:
                graph_results = await graph.graph_search(request.query, max_depth=2)
                if graph_results:
                    graph_context = {
                        'nodes': graph_results[0].get('nodes', []) if graph_results else [],
                        'relationships': graph_results[0].get('relationships', []) if graph_results else []
                    }
            except Exception as e:
                logger.warning(f'图谱搜索失败: {str(e)}')
        
        # 生成回答
        if context_text:
            answer = await rag.generate_answer(request.query, context_text)
        else:
            # 没有上下文时使用基础回答
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                openai_api_key=settings.OPENAI_API_KEY,
                openai_api_base=settings.OPENAI_API_BASE,
                model=settings.OPENAI_MODEL,
                temperature=settings.TEMPERATURE
            )
            response = await llm.ainvoke(f'作为智能客服助手，请回答以下问题：{request.query}')
            answer = response.content
        
        # 保存助手消息
        assistant_message = Message(
            conversation_id=conversation.id,
            role='assistant',
            content=answer,
            metadata={
                'sources': sources,
                'graph_context': graph_context,
                'response_time': time.time() - start_time
            }
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        
        logger.info(f'对话 {conversation.id} 回答生成成功，耗时 {time.time() - start_time:.2f}s')
        
        return ChatResponse(
            answer=answer,
            conversation_id=conversation.id,
            message_id=assistant_message.id,
            sources=sources[:5],  # 限制返回的源数量
            graph_context=graph_context,
            metadata={
                'response_time': time.time() - start_time,
                'sources_count': len(sources),
                'used_rag': request.use_rag,
                'used_graph': request.use_graph
            }
        )
        
    except Exception as e:
        logger.error(f'对话处理失败: {str(e)}')
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'对话处理失败: {str(e)}'
        )

@router.delete('/conversations/{conversation_id}')
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''删除对话'''
    conversation = db.query(Conversation).filter(
        Conversation.id == conversation_id,
        Conversation.user_id == current_user.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='对话不存在'
        )
    
    db.delete(conversation)
    db.commit()
    
    logger.info(f'用户 {current_user.username} 删除对话: {conversation_id}')
    return {'message': '对话已删除'}