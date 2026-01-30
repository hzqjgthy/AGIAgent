"""
WebSocket连接管理器
管理所有WebSocket连接
"""
from fastapi import WebSocket
from typing import Dict, List
import logging
import json

logger = logging.getLogger(__name__)

class WebSocketManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        """初始化管理器"""
        # 存储所有活跃的WebSocket连接 {client_id: websocket}
        self.active_connections: Dict[str, WebSocket] = {}
        # 存储客户端消息历史 {client_id: [messages]}
        self.connection_history: Dict[str, List[Dict]] = {}
    
    async def connect(self, websocket: WebSocket, client_id: str):
        """
        接受新的WebSocket连接
        
        Args:
            websocket: WebSocket连接对象
            client_id: 客户端ID
        """
        await websocket.accept()
        self.active_connections[client_id] = websocket
        self.connection_history[client_id] = []
        
        # 发送欢迎消息
        await self.send_message(
            websocket,
            {
                'type': 'system',
                'message': f'✅ 成功连接到智能客服系统 (客户端ID: {client_id})',
                'client_id': client_id
            }
        )
        
        logger.info(f'📱 新客户端连接: {client_id}')
    
    def disconnect(self, websocket: WebSocket, client_id: str):
        """
        断开WebSocket连接
        
        Args:
            websocket: WebSocket连接对象
            client_id: 客户端ID
        """
        if client_id in self.active_connections:
            del self.active_connections[client_id]
        
        if client_id in self.connection_history:
            history = self.connection_history[client_id]
            logger.info(f'💾 客户端 {client_id} 断开连接，保存了 {len(history)} 条消息')
            del self.connection_history[client_id]
        
        logger.info(f'📴 客户端断开: {client_id}')
    
    async def send_message(self, websocket: WebSocket, message: Dict) -> bool:
        """
        发送消息到特定的WebSocket连接
        
        Args:
            websocket: WebSocket连接对象
            message: 要发送的消息字典
            
        Returns:
            是否发送成功
        """
        try:
            await websocket.send_json(message)
            return True
        except Exception as e:
            logger.error(f'发送消息失败: {str(e)}')
            return False
    
    async def broadcast(self, message: Dict, exclude_client: Optional[str] = None):
        """
        广播消息到所有连接的客户端
        
        Args:
            message: 要广播的消息
            exclude_client: 要排除的客户端ID
        """
        disconnected_clients = []
        
        for client_id, connection in self.active_connections.items():
            if exclude_client and client_id == exclude_client:
                continue
            
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f'广播到客户端 {client_id} 失败: {str(e)}')
                disconnected_clients.append(client_id)
        
        # 清理断开的连接
        for client_id in disconnected_clients:
            self.disconnect(self.active_connections[client_id], client_id)
    
    def add_to_history(self, client_id: str, message: Dict):
        """
        添加消息到客户端历史记录
        
        Args:
            client_id: 客户端ID
            message: 消息字典
        """
        if client_id not in self.connection_history:
            self.connection_history[client_id] = []
        
        self.connection_history[client_id].append(message)
        
        # 限制历史记录数量（保留最近100条）
        if len(self.connection_history[client_id]) > 100:
            self.connection_history[client_id] = self.connection_history[client_id][-100:]
    
    def get_history(self, client_id: str, limit: int = 10) -> List[Dict]:
        """
        获取客户端的消息历史
        
        Args:
            client_id: 客户端ID
            limit: 返回的消息数量限制
            
        Returns:
            消息历史列表
        """
        if client_id not in self.connection_history:
            return []
        
        return self.connection_history[client_id][-limit:]
    
    def get_connection_count(self) -> int:
        """获取当前活跃连接数"""
        return len(self.active_connections)
    
    def get_active_clients(self) -> List[str]:
        """获取所有活跃客户端ID列表"""
        return list(self.active_connections.keys())

# 全局WebSocket管理器实例
websocket_manager = WebSocketManager()