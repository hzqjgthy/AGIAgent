"""
RAG和GraphRAG API路由
处理智能检索、知识图谱查询等
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import logging

from app.database.database import get_db
from app.models.models import User
from app.models.schemas import (
    RAGQueryRequest, RAGQueryResponse,
    GraphQueryRequest, GraphQueryResponse,
    SearchRequest, SearchResponse
)
from app.core.security import get_current_active_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/rag", tags=["RAG & GraphRAG"])


@router.post("/query", response_model=RAGQueryResponse)
async def rag_query(
    request: RAGQueryRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    RAG智能查询
    
    使用向量检索增强生成，从知识库中检索相关内容并生成回答
    
    Args:
        request: RAG查询请求
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        RAG查询响应
    """
    try:
        from app.main import app
        
        if not hasattr(app.state, 'rag_engine'):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="RAG引擎未初始化"
            )
        
        # 执行RAG检索
        results = await app.state.rag_engine.search(
            query=request.query,
            kb_id=request.kb_id,
            top_k=request.top_k
        )
        
        # 构建上下文
        context = "\n\n".join([r.get('content', '') for r in results])
        
        # 生成回答
        answer = await app.state.rag_engine.generate_answer(
            query=request.query,
            context=context
        )
        
        # 计算置信度
        confidence = 0.0
        if results:
            confidence = sum([r.get('score', 0.0) for r in results]) / len(results)
        
        # 格式化来源
        sources = []
        for r in results:
            sources.append({
                'content': r.get('content', '')[:200] + "...",
                'metadata': r.get('metadata', {}),
                'score': r.get('score', 0.0)
            })
        
        logger.info(f"RAG查询成功: query='{request.query}', sources={len(sources)}")
        
        return RAGQueryResponse(
            answer=answer,
            sources=sources,
            confidence=confidence
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"RAG查询失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"RAG查询失败: {str(e)}"
        )


@router.post("/graph/query", response_model=GraphQueryResponse)
async def graph_query(
    request: GraphQueryRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    GraphRAG图谱查询
    
    使用知识图谱进行多跳推理查询
    
    Args:
        request: 图谱查询请求
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        图谱查询响应
    """
    try:
        from app.main import app
        
        if not hasattr(app.state, 'graph_engine'):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GraphRAG引擎未初始化"
            )
        
        # 执行图谱查询
        result = await app.state.graph_engine.query_graph(
            query_text=request.query,
            kb_id=request.kb_id,
            max_depth=request.max_depth or 3
        )
        
        logger.info(f"GraphRAG查询成功: query='{request.query}', entities={len(result.get('entities', []))}")
        
        return GraphQueryResponse(
            entities=result.get('entities', []),
            relations=result.get('relations', []),
            paths=result.get('paths', []),
            metadata=result.get('metadata', {})
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"GraphRAG查询失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"GraphRAG查询失败: {str(e)}"
        )


@router.post("/search", response_model=SearchResponse)
async def hybrid_search(
    request: SearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    混合搜索（RAG + GraphRAG）
    
    结合向量检索和图谱推理，提供更全面的搜索结果
    
    Args:
        request: 搜索请求
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        混合搜索响应
    """
    try:
        from app.main import app
        
        rag_results = []
        graph_results = None
        
        # RAG检索
        if request.use_vector and hasattr(app.state, 'rag_engine'):
            rag_results = await app.state.rag_engine.search(
                query=request.query,
                kb_id=request.kb_id,
                top_k=request.top_k or 5
            )
        
        # GraphRAG检索
        if request.use_graph and hasattr(app.state, 'graph_engine'):
            graph_results = await app.state.graph_engine.query_graph(
                query_text=request.query,
                kb_id=request.kb_id,
                max_depth=2
            )
        
        # 合并结果
        combined_answer = ""
        all_sources = []
        
        if rag_results:
            combined_answer += "向量检索结果:\n"
            for r in rag_results[:3]:
                combined_answer += f"- {r.get('content', '')[:100]}...\n"
                all_sources.append({
                    'type': 'vector',
                    'content': r.get('content', ''),
                    'score': r.get('score', 0.0)
                })
        
        if graph_results and graph_results.get('entities'):
            combined_answer += "\n知识图谱结果:\n"
            for e in graph_results['entities'][:3]:
                combined_answer += f"- {e.get('name', '')}: {e.get('description', '')}\n"
                all_sources.append({
                    'type': 'graph',
                    'content': f"{e.get('name', '')}: {e.get('description', '')}",
                    'score': 0.8
                })
        
        logger.info(f"混合搜索成功: query='{request.query}', results={len(all_sources)}")
        
        return SearchResponse(
            answer=combined_answer,
            sources=all_sources,
            rag_results=rag_results,
            graph_results=graph_results
        )
        
    except Exception as e:
        logger.error(f"混合搜索失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"混合搜索失败: {str(e)}"
        )


@router.get("/health")
async def check_rag_health():
    """
    检查RAG系统健康状态
    
    Returns:
        健康状态信息
    """
    try:
        from app.main import app
        
        health_status = {
            'rag_engine': False,
            'graph_engine': False
        }
        
        if hasattr(app.state, 'rag_engine'):
            health_status['rag_engine'] = True
        
        if hasattr(app.state, 'graph_engine'):
            health_status['graph_engine'] = True
        
        return {
            'status': 'healthy' if all(health_status.values()) else 'degraded',
            'engines': health_status
        }
        
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}", exc_info=True)
        return {
            'status': 'unhealthy',
            'error': str(e)
        }