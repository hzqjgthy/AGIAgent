from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from app.services.rag.rag_service import rag_service
from app.services.graphrag.graphrag_service import graphrag_service
from loguru import logger

router = APIRouter()

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    use_rag: bool = True
    use_graphrag: bool = True
    conversation_history: Optional[List[Dict]] = []

class ChatResponse(BaseModel):
    answer: str
    session_id: str
    sources: List[Dict] = []
    rag_used: bool = False
    graphrag_used: bool = False
    confidence: float = 0.0

@router.post('/message', response_model=ChatResponse)
async def chat_message(request: ChatRequest):
    '''处理用户聊天消息'''
    try:
        logger.info(f'收到消息: {request.message[:50]}...')
        
        # 初始化响应
        answer = ''
        sources = []
        rag_used = False
        graphrag_used = False
        confidence = 0.5
        
        # 1. 尝试RAG
        if request.use_rag:
            try:
                rag_result = rag_service.generate_answer(request.message, request.conversation_history)
                if rag_result.get('answer') and '错误' not in rag_result.get('answer', ''):
                    answer = rag_result['answer']
                    sources = rag_result.get('source_documents', [])
                    rag_used = True
                    confidence = 0.8
                    logger.info('RAG生成答案成功')
            except Exception as e:
                logger.warning(f'RAG处理失败: {e}')
        
        # 2. 尝试GraphRAG（如果RAG失败或同时启用）
        if request.use_graphrag and (not rag_used or request.use_rag):
            try:
                graph_result = graphrag_service.search_graph(request.message)
                if graph_result.get('used'):
                    if not answer:
                        answer = graph_result['answer']
                    else:
                        # 结合两个答案
                        answer = f'{answer}\n\n【知识图谱补充】\n{graph_result["answer"]}'
                    graphrag_used = True
                    confidence = 0.9
                    logger.info('GraphRAG生成答案成功')
            except Exception as e:
                logger.warning(f'GraphRAG处理失败: {e}')
        
        # 3. 如果都失败，使用默认回复
        if not answer:
            answer = '您好！我是智能客服助手。我可以帮您解答问题。请问有什么可以帮您的吗？'
            confidence = 0.3
        
        return ChatResponse(
            answer=answer,
            session_id=request.session_id or 'session_' + str(hash(request.message)),
            sources=sources,
            rag_used=rag_used,
            graphrag_used=graphrag_used,
            confidence=confidence
        )
    
    except Exception as e:
        logger.error(f'聊天处理失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/search')
async def search_documents(query: str, k: int = 5):
    '''搜索相关文档'''
    try:
        results = rag_service.similarity_search(query, k)
        return {'results': results, 'count': len(results)}
    except Exception as e:
        logger.error(f'文档搜索失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/history/{session_id}')
async def get_conversation_history(session_id: str):
    '''获取对话历史'''
    return {
        'session_id': session_id,
        'messages': [],
        'count': 0
    }
