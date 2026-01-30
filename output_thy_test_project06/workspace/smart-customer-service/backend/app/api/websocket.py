from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from typing import Optional
from app.api.deps import get_current_user_from_token
from app.services.websocket.websocket_service import websocket_endpoint, manager
from loguru import logger

router = APIRouter(prefix='/ws', tags=['WebSocket'])

@router.websocket('/chat')
async def websocket_chat_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None)
):
    """
    WebSocket聊天端点
    
    Args:
        websocket: WebSocket连接
        token: JWT认证令牌（通过查询参数传递）
    """
    try:
        # 验证Token并获取用户
        if not token:
            await websocket.close(code=1008, reason='Token missing')
            return
        
        user = await get_current_user_from_token(token)
        
        if not user:
            await websocket.close(code=1008, reason='Invalid token')
            return
        
        if not user.is_active:
            await websocket.close(code=1008, reason='User inactive')
            return
        
        # 使用用户ID建立WebSocket连接
        await websocket_endpoint(websocket, user.id)
        
    except WebSocketDisconnect:
        logger.info(f'WebSocket disconnected normally')
    except Exception as e:
        logger.error(f'WebSocket error: {str(e)}')
        try:
            await websocket.close(code=1011, reason=f'Server error: {str(e)}')
        except:
            pass

@router.get('/status')
async def get_websocket_status():
    """
    获取WebSocket服务状态
    
    Returns:
        WebSocket连接统计信息
    """
    return {
        'active_connections': manager.get_active_count(),
        'status': 'running'
    }