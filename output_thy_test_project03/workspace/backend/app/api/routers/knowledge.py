"""
知识库管理API路由
"""
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import datetime
import logging
import os

from app.services.rag.rag_service import rag_service
from app.services.graphrag.graphrag_service import graphrag_service
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

class DocumentInfo(BaseModel):
    """文档信息模型"""
    id: str
    title: str
    content: str
    metadata: Optional[Dict] = {}

class DocumentUploadResponse(BaseModel):
    """文档上传响应"""
    success: bool
    message: str
    document_id: Optional[str] = None
    chunks_created: int = 0

@router.post('/upload', response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)) -> DocumentUploadResponse:
    """
    上传文档到知识库
    
    Args:
        file: 上传的文件
        
    Returns:
        上传结果
    """
    try:
        # 读取文件内容
        content = await file.read()
        text_content = content.decode('utf-8')
        
        # 创建文档数据
        document_data = {
            'id': f'doc_{datetime.utcnow().timestamp()}',
            'content': text_content,
            'metadata': {
                'filename': file.filename,
                'file_type': file.content_type,
                'upload_date': datetime.utcnow().isoformat()
            }
        }
        
        # 添加到向量数据库
        doc_ids = rag_service.add_documents([document_data])
        
        # 同时构建知识图谱
        graphrag_service.build_knowledge_graph_from_text(text_content)
        
        logger.info(f'✅ 文档上传成功: {file.filename}')
        
        return DocumentUploadResponse(
            success=True,
            message=f'文档 {file.filename} 上传成功',
            document_id=doc_ids[0] if doc_ids else None,
            chunks_created=1
        )
        
    except Exception as e:
        logger.error(f'文档上传失败: {str(e)}')
        raise HTTPException(status_code=500, detail=f'文档上传失败: {str(e)}')

@router.post('/add', response_model=DocumentUploadResponse)
async def add_document(document: DocumentInfo) -> DocumentUploadResponse:
    """
    直接添加文本文档到知识库
    
    Args:
        document: 文档信息
        
    Returns:
        添加结果
    """
    try:
        # 准备文档数据
        document_data = {
            'id': document.id or f'doc_{datetime.utcnow().timestamp()}',
            'content': document.content,
            'metadata': {
                'title': document.title,
                'created_at': datetime.utcnow().isoformat(),
                **(document.metadata or {})
            }
        }
        
        # 添加到向量数据库
        doc_ids = rag_service.add_documents([document_data])
        
        # 构建知识图谱
        graphrag_service.build_knowledge_graph_from_text(document.content)
        
        logger.info(f'✅ 文档添加成功: {document.title}')
        
        return DocumentUploadResponse(
            success=True,
            message=f'文档 {document.title} 添加成功',
            document_id=doc_ids[0] if doc_ids else None,
            chunks_created=1
        )
        
    except Exception as e:
        logger.error(f'文档添加失败: {str(e)}')
        raise HTTPException(status_code=500, detail=f'文档添加失败: {str(e)}')

@router.post('/batch')
async def batch_add_documents(documents: List[DocumentInfo]) -> Dict:
    """
    批量添加文档
    
    Args:
        documents: 文档列表
        
    Returns:
        批量添加结果
    """
    try:
        if len(documents) > 100:
            raise HTTPException(status_code=400, detail='单次最多添加100个文档')
        
        # 准备文档数据
        documents_data = []
        for doc in documents:
            documents_data.append({
                'id': doc.id or f'doc_{datetime.utcnow().timestamp()}_{len(documents_data)}',
                'content': doc.content,
                'metadata': {
                    'title': doc.title,
                    'created_at': datetime.utcnow().isoformat(),
                    **(doc.metadata or {})
                }
            })
        
        # 批量添加
        doc_ids = rag_service.add_documents(documents_data)
        
        # 为每个文档构建知识图谱
        for doc_data in documents_data:
            graphrag_service.build_knowledge_graph_from_text(doc_data['content'])
        
        logger.info(f'✅ 批量添加文档成功: {len(documents)} 个文档')
        
        return {
            'success': True,
            'message': f'成功添加 {len(documents)} 个文档',
            'document_ids': doc_ids
        }
        
    except Exception as e:
        logger.error(f'批量添加文档失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/search')
async def search_knowledge(
    query: str,
    n_results: int = 5,
    use_graph: bool = False
) -> Dict:
    """
    搜索知识库
    
    Args:
        query: 搜索查询
        n_results: 返回结果数量
        use_graph: 是否使用图搜索
        
    Returns:
        搜索结果
    """
    try:
        if use_graph:
            # 使用知识图谱搜索
            results = graphrag_service.graph_search(
                query=query,
                max_depth=2,
                limit=n_results
            )
            
            return {
                'approach': 'graph',
                'results': results,
                'count': len(results)
            }
        else:
            # 使用向量搜索
            results = rag_service.similarity_search(
                query=query,
                n_results=n_results
            )
            
            return {
                'approach': 'vector',
                'results': results,
                'count': len(results)
            }
            
    except Exception as e:
        logger.error(f'知识库搜索失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.delete('/{document_id}')
async def delete_document(document_id: str) -> Dict:
    """
    删除文档
    
    Args:
        document_id: 文档ID
        
    Returns:
        删除结果
    """
    try:
        success = rag_service.delete_documents([document_id])
        
        if success:
            return {
                'success': True,
                'message': f'文档 {document_id} 删除成功'
            }
        else:
            raise HTTPException(status_code=500, detail='删除失败')
            
    except Exception as e:
        logger.error(f'删除文档失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/stats')
async def get_knowledge_stats() -> Dict:
    """获取知识库统计信息"""
    try:
        chroma_stats = rag_service.get_collection_stats()
        graph_stats = graphrag_service.get_graph_stats()
        
        return {
            'vector_database': chroma_stats,
            'graph_database': graph_stats,
            'last_updated': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f'获取统计信息失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/clear')
async def clear_knowledge_base() -> Dict:
    """清空知识库"""
    try:
        # 清空向量数据库
        rag_clear = rag_service.clear_collection()
        
        # 清空图数据库
        graph_clear = graphrag_service.clear_graph()
        
        if rag_clear and graph_clear:
            return {
                'success': True,
                'message': '知识库已清空'
            }
        else:
            raise HTTPException(status_code=500, detail='清空失败')
            
    except Exception as e:
        logger.error(f'清空知识库失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))