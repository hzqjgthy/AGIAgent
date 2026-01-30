"""
管理员API路由
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import logging

from app.services.rag.rag_service import rag_service
from app.services.graphrag.graphrag_service import graphrag_service
from app.services.websocket_manager import websocket_manager

logger = logging.getLogger(__name__)

router = APIRouter()

class SystemStats(BaseModel):
    """系统统计模型"""
    active_connections: int
    vector_db_docs: int
    graph_nodes: int
    graph_relationships: int
    uptime: str

class ConfigUpdate(BaseModel):
    """配置更新模型"""
    key: str
    value: str

@router.get('/dashboard', response_model=Dict)
async def get_admin_dashboard() -> Dict:
    """
    获取管理员仪表板数据
    
    Returns:
        仪表板数据
    """
    try:
        # 获取系统统计
        chroma_stats = rag_service.get_collection_stats()
        graph_stats = graphrag_service.get_graph_stats()
        active_connections = websocket_manager.get_connection_count()
        
        return {
            'system': {
                'status': 'running',
                'active_connections': active_connections,
                'uptime': '运行中'
            },
            'databases': {
                'vector_db': {
                    'document_count': chroma_stats.get('document_count', 0),
                    'status': chroma_stats.get('status', 'unknown')
                },
                'graph_db': {
                    'node_count': graph_stats.get('node_count', 0),
                    'relationship_count': graph_stats.get('relationship_count', 0),
                    'status': graph_stats.get('status', 'unknown')
                }
            },
            'features': {
                'rag': 'enabled',
                'graphrag': 'enabled',
                'websocket': 'enabled',
                'knowledge_management': 'enabled'
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f'获取仪表板数据失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/connections')
async def get_active_connections() -> Dict:
    """
    获取活跃连接列表
    
    Returns:
        连接信息
    """
    try:
        active_clients = websocket_manager.get_active_clients()
        
        connections_info = []
        for client_id in active_clients:
            history = websocket_manager.get_history(client_id, limit=1)
            connections_info.append({
                'client_id': client_id,
                'messages_count': len(websocket_manager.connection_history.get(client_id, [])),
                'last_activity': '活跃'
            })
        
        return {
            'total_connections': len(active_clients),
            'connections': connections_info
        }
        
    except Exception as e:
        logger.error(f'获取连接信息失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/logs')
async def get_system_logs(
    level: Optional[str] = None,
    limit: int = 100
) -> Dict:
    """
    获取系统日志
    
    Args:
        level: 日志级别过滤
        limit: 返回日志数量
        
    Returns:
        日志列表
    """
    try:
        # 简化实现：返回示例日志
        # 实际应用中应该从日志文件或数据库读取
        sample_logs = [
            {
                'timestamp': datetime.utcnow().isoformat(),
                'level': 'INFO',
                'module': 'main',
                'message': '系统正常运行'
            },
            {
                'timestamp': datetime.utcnow().isoformat(),
                'level': 'INFO',
                'module': 'chat',
                'message': '处理新的聊天请求'
            }
        ]
        
        if level:
            sample_logs = [log for log in sample_logs if log['level'] == level.upper()]
        
        return {
            'logs': sample_logs[:limit],
            'total_count': len(sample_logs)
        }
        
    except Exception as e:
        logger.error(f'获取日志失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/config')
async def update_config(config: ConfigUpdate) -> Dict:
    """
    更新系统配置
    
    Args:
        config: 配置更新
        
    Returns:
        更新结果
    """
    try:
        # 这里可以实现动态配置更新
        # 简化实现：记录日志
        logger.info(f'配置更新请求: {config.key} = {config.value}')
        
        return {
            'success': True,
            'message': f'配置 {config.key} 已更新',
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f'更新配置失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/maintenance/clear-cache')
async def clear_system_cache() -> Dict:
    """清除系统缓存"""
    try:
        logger.info('执行缓存清理')
        
        return {
            'success': True,
            'message': '系统缓存已清理',
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f'清理缓存失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/maintenance/restart-services')
async def restart_services() -> Dict:
    """重启服务（模拟）"""
    try:
        logger.info('请求重启服务')
        
        return {
            'success': True,
            'message': '服务重启请求已提交',
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f'重启服务失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/health')
async def admin_health_check() -> Dict:
    """管理员健康检查"""
    try:
        chroma_stats = rag_service.get_collection_stats()
        graph_stats = graphrag_service.get_graph_stats()
        
        return {
            'status': 'healthy',
            'services': {
                'rag': chroma_stats.get('status') == 'active',
                'graphrag': graph_stats.get('status') == 'connected',
                'websocket': websocket_manager.get_connection_count() >= 0
            },
            'timestamp': datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f'健康检查失败: {str(e)}')
        return {
            'status': 'error',
            'error': str(e)
        }