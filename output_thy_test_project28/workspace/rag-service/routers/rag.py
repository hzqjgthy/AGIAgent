from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime
import time

from database import get_db
from models import DocumentChunk, RetrievalLog
from schemas import RAGQueryRequest, RAGQueryResponse
from utils import get_chroma_client, get_text_embedding, format_search_results
from config import settings

router = APIRouter()


@router.post('/query', response_model=RAGQueryResponse)
async def query_rag(
    request: RAGQueryRequest,
    db: Session = Depends(get_db)
):
    """执行RAG查询"""
    start_time = time.time()
    
    try:
        # 获取ChromaDB客户端
        client = get_chroma_client()
        collection = client.get_or_create_collection(
            name=settings.CHROMADB_COLLECTION
        )
        
        # 生成查询嵌入
        query_embedding = get_text_embedding(request.query)
        
        # 执行向量搜索
        search_results = collection.query(
            query_embeddings=[query_embedding],
            n_results=request.top_k,
            where=request.filters if request.filters else None
        )
        
        # 格式化结果
        formatted_results = []
        if search_results and 'documents' in search_results:
            for i, doc in enumerate(search_results['documents'][0]):
                result = {
                    'id': search_results['ids'][0][i] if 'ids' in search_results and search_results['ids'] else '',
                    'content': doc,
                    'metadata': search_results['metadatas'][0][i] if 'metadatas' in search_results and search_results['metadatas'] else {},
                    'score': 1.0 - search_results['distances'][0][i] if 'distances' in search_results and search_results['distances'] else 0.0
                }
                formatted_results.append(result)
        
        # 计算搜索时间
        search_time = (time.time() - start_time) * 1000
        
        # 记录检索日志
        log_entry = RetrievalLog(
            query=request.query,
            results_count=len(formatted_results),
            avg_score=sum(r['score'] for r in formatted_results) / len(formatted_results) if formatted_results else 0,
            search_time_ms=int(search_time),
            metadata={
                'top_k': request.top_k,
                'filters': request.filters
            }
        )
        db.add(log_entry)
        db.commit()
        
        return RAGQueryResponse(
            query=request.query,
            results=formatted_results,
            total_results=len(formatted_results),
            search_time=search_time / 1000
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'RAG查询失败: {str(e)}'
        )


@router.post('/process')
async def process_document(
    document_id: int,
    content: str,
    title: str,
    metadata: Dict[str, Any] = None,
    db: Session = Depends(get_db)
):
    """处理文档并添加到向量数据库"""
    try:
        from utils import chunk_document, get_text_embedding, compute_text_hash
        
        # 分块文档
        chunks = chunk_document(content)
        
        # 获取ChromaDB客户端
        client = get_chroma_client()
        collection = client.get_or_create_collection(
            name=settings.CHROMADB_COLLECTION
        )
        
        processed_chunks = []
        chunk_embeddings = []
        chunk_ids = []
        chunk_metadatas = []
        
        for idx, chunk in enumerate(chunks):
            # 生成嵌入
            embedding = get_text_embedding(chunk)
            
            # 生成唯一ID
            chunk_id = f'doc_{document_id}_chunk_{idx}_{compute_text_hash(chunk[:100])}'
            
            # 准备元数据
            chunk_metadata = {
                'document_id': document_id,
                'chunk_index': idx,
                'title': title,
                **(metadata or {})
            }
            
            chunk_embeddings.append(embedding)
            chunk_ids.append(chunk_id)
            chunk_metadatas.append(chunk_metadata)
            processed_chunks.append(chunk)
            
            # 保存到数据库
            db_chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=idx,
                content=chunk,
                embedding_id=chunk_id,
                metadata=chunk_metadata
            )
            db.add(db_chunk)
        
        # 批量添加到ChromaDB
        if chunk_embeddings:
            collection.add(
                embeddings=chunk_embeddings,
                documents=processed_chunks,
                ids=chunk_ids,
                metadatas=chunk_metadatas
            )
        
        db.commit()
        
        return {
            'message': '文档处理成功',
            'document_id': document_id,
            'chunk_count': len(chunks),
            'chunks_processed': len(processed_chunks)
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'文档处理失败: {str(e)}'
        )


@router.delete('/documents/{document_id}')
async def delete_document_from_rag(
    document_id: int,
    db: Session = Depends(get_db)
):
    """从向量数据库中删除文档"""
    try:
        # 获取ChromaDB客户端
        client = get_chroma_client()
        collection = client.get_or_create_collection(
            name=settings.CHROMADB_COLLECTION
        )
        
        # 查找文档的所有分块
        chunks = db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).all()
        
        if not chunks:
            return {'message': '文档不存在', 'document_id': document_id}
        
        # 删除向量
        chunk_ids = [chunk.embedding_id for chunk in chunks if chunk.embedding_id]
        if chunk_ids:
            collection.delete(ids=chunk_ids)
        
        # 删除数据库记录
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete()
        db.commit()
        
        return {
            'message': '文档已删除',
            'document_id': document_id,
            'chunks_deleted': len(chunks)
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'删除文档失败: {str(e)}'
        )


@router.get('/stats')
async def get_rag_stats(db: Session = Depends(get_db)):
    """获取RAG统计信息"""
    try:
        client = get_chroma_client()
        collection = client.get_or_create_collection(
            name=settings.CHROMADB_COLLECTION
        )
        
        # 获取集合统计
        collection_count = collection.count()
        
        # 获取数据库统计
        total_chunks = db.query(DocumentChunk).count()
        
        # 最近检索统计
        recent_queries = db.query(RetrievalLog).order_by(
            RetrievalLog.created_at.desc()
        ).limit(10).all()
        
        return {
            'total_documents': collection_count,
            'total_chunks': total_chunks,
            'collection_name': settings.CHROMADB_COLLECTION,
            'recent_queries': [
                {
                    'query': log.query,
                    'results_count': log.results_count,
                    'avg_score': log.avg_score,
                    'timestamp': log.created_at.isoformat()
                }
                for log in recent_queries
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取统计信息失败: {str(e)}'
        )