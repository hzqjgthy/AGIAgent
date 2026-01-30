"""
健康检查路由
"""
from fastapi import APIRouter, Depends
from typing import Dict
import logging

from app.database.connection import db_manager
from app.services.rag.rag_service import rag_service
from app.services.graphrag.graphrag_service import graphrag_service

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get('/')
async def health_check() -> Dict:
    """基本健康检查"""
    return {
        'status': 'healthy',
        'service': '智能客服系统',
        'version': '1.0.0'
    }

@router.get('/detailed')
async def detailed_health_check() -> Dict:
    """详细健康检查"""
    health_status = {
        'status': 'healthy',
        'services': {}
    }
    
    # 检查数据库
    try:
        db_stats = db_manager.create_session()
        health_status['services']['database'] = {
            'status': 'connected',
            'type': 'PostgreSQL'
        }
        db_stats.close()
    except Exception as e:
        health_status['services']['database'] = {
            'status': 'disconnected',
            'error': str(e)
        }
        health_status['status'] = 'unhealthy'
    
    # 检查向量数据库（ChromaDB）
    try:
        chroma_stats = rag_service.get_collection_stats()
        health_status['services']['chromadb'] = {
            'status': 'connected',
            'document_count': chroma_stats.get('document_count', 0)
        }
    except Exception as e:
        health_status['services']['chromadb'] = {
            'status': 'error',
            'error': str(e)
        }
    
    # 检查图数据库（Neo4j）
    try:
        graph_stats = graphrag_service.get_graph_stats()
        health_status['services']['neo4j'] = graph_stats
    except Exception as e:
        health_status['services']['neo4j'] = {
            'status': 'error',
            'error': str(e)
        }
    
    return health_status

@router.get('/stats')
async def get_system_stats() -> Dict:
    """获取系统统计信息"""
    try:
        chroma_stats = rag_service.get_collection_stats()
        graph_stats = graphrag_service.get_graph_stats()
        
        return {
            'vector_database': {
                'documents': chroma_stats.get('document_count', 0),
                'status': chroma_stats.get('status', 'unknown')
            },
            'graph_database': {
                'nodes': graph_stats.get('node_count', 0),
                'relationships': graph_stats.get('relationship_count', 0),
                'status': graph_stats.get('status', 'unknown')
            }
        }
    except Exception as e:
        logger.error(f'获取系统统计失败: {str(e)}')
        return {'error': str(e)}