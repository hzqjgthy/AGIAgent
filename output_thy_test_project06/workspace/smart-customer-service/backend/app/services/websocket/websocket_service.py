from typing import Dict, Set, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect
from datetime import datetime
import json
import asyncio
from loguru import logger
from app.services.graphrag.graphrag_service import get_graphrag_service
from app.services.rag.rag_service import get_rag_service
from app.services.llm.llm_service import get_llm_service
from app.core.config import settings

class ConnectionManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        # 用户ID到WebSocket连接的映射
        self.active_connections: Dict[int, WebSocket] = {}
        # 存储未认证的连接（等待认证）
        self.pending_connections: Set[WebSocket] = set()
    
    async def connect(self, websocket: WebSocket):
        """接受新连接"""
        await websocket.accept()
        self.pending_connections.add(websocket)
        logger.info('New WebSocket connection pending')
    
    async def authenticate(self, websocket: WebSocket, user_id: int):
        """认证连接"""
        if websocket in self.pending_connections:
            self.pending_connections.remove(websocket)
            self.active_connections[user_id] = websocket
            logger.info(f'WebSocket connection authenticated for user {user_id}')
            return True
        return False
    
    def disconnect(self, user_id: int):
        """断开连接"""
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            logger.info(f'WebSocket connection closed for user {user_id}')
    
    async def send_personal_message(self, message: str, user_id: int):
        """发送个人消息"""
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            try:
                await websocket.send_text(message)
            except Exception as e:
                logger.error(f'Failed to send message to user {user_id}: {str(e)}')
                self.disconnect(user_id)
    
    async def broadcast(self, message: str):
        """广播消息给所有连接"""
        disconnected_users = []
        
        for user_id, websocket in self.active_connections.items():
            try:
                await websocket.send_text(message)
            except Exception as e:
                logger.error(f'Failed to broadcast to user {user_id}: {str(e)}')
                disconnected_users.append(user_id)
        
        # 清理断开的连接
        for user_id in disconnected_users:
            self.disconnect(user_id)
    
    def get_active_count(self) -> int:
        """获取活跃连接数"""
        return len(self.active_connections)

class WebSocketMessageHandler:
    """WebSocket消息处理器"""
    
    def __init__(self, manager: ConnectionManager):
        self.manager = manager
        self.graphrag_service = get_graphrag_service()
        self.rag_service = get_rag_service()
        self.llm_service = get_llm_service()
    
    async def handle_message(
        self,
        websocket: WebSocket,
        user_id: int,
        data: dict
    ):
        """
        处理接收到的消息
        
        Args:
            websocket: WebSocket连接
            user_id: 用户ID
            data: 消息数据
        """
        try:
            message_type = data.get('type')
            
            if message_type == 'chat':
                await self._handle_chat_message(websocket, user_id, data)
            elif message_type == 'ping':
                await self._handle_ping(websocket)
            elif message_type == 'typing':
                await self._handle_typing(user_id, data)
            else:
                await self._send_error(websocket, f'Unknown message type: {message_type}')
        except Exception as e:
            logger.error(f'Error handling message: {str(e)}')
            await self._send_error(websocket, str(e))
    
    async def _handle_chat_message(
        self,
        websocket: WebSocket,
        user_id: int,
        data: dict
    ):
        """处理聊天消息"""
        try:
            query = data.get('query', '')
            conversation_id = data.get('conversation_id')
            use_graph = data.get('use_graph', True)
            
            if not query:
                await self._send_error(websocket, 'Query is required')
                return
            
            logger.info(f'Processing chat message from user {user_id}: {query[:50]}...')
            
            # 发送处理中状态
            await self._send_status(websocket, 'processing')
            
            # 使用GraphRAG或RAG检索
            if use_graph and settings.GRAPHRAG_ENABLED:
                result = self.graphrag_service.answer_with_graph(query=query)
            else:
                result = self.rag_service.answer_question(query=query)
            
            # 构建LLM提示词
            prompt = result.get('answer', query)
            
            # 流式生成回答
            await self._stream_llm_response(
                websocket,
                prompt,
                result
            )
            
        except Exception as e:
            logger.error(f'Error in handle_chat_message: {str(e)}')
            await self._send_error(websocket, str(e))
    
    async def _stream_llm_response(
        self,
        websocket: WebSocket,
        prompt: str,
        rag_result: dict
    ):
        """流式发送LLM响应"""
        try:
            # 发送元数据
            metadata = {
                'type': 'metadata',
                'sources': rag_result.get('sources', []),
                'confidence': rag_result.get('confidence', 0.0),
                'graph_enhanced': rag_result.get('graph_enhanced', False),
                'graph_stats': rag_result.get('graph_stats', {})
            }
            await websocket.send_text(json.dumps(metadata))
            
            # 流式生成并发送内容
            full_response = ''
            async for chunk in self.llm_service.generate_stream(prompt):
                full_response += chunk
                
                # 发送内容块
                chunk_message = {
                    'type': 'chunk',
                    'content': chunk
                }
                await websocket.send_text(json.dumps(chunk_message))
            
            # 发送完成信号
            done_message = {
                'type': 'done',
                'full_content': full_response,
                'timestamp': datetime.utcnow().isoformat()
            }
            await websocket.send_text(json.dumps(done_message))
            
            logger.info('✅ Stream response completed')
            
        except Exception as e:
            logger.error(f'Error in stream_llm_response: {str(e)}')
            await self._send_error(websocket, str(e))
    
    async def _handle_ping(self, websocket: WebSocket):
        """处理ping消息"""
        pong_message = {
            'type': 'pong',
            'timestamp': datetime.utcnow().isoformat()
        }
        await websocket.send_text(json.dumps(pong_message))
    
    async def _handle_typing(self, user_id: int, data: dict):
        """处理输入状态（可扩展用于通知其他用户）"""
        is_typing = data.get('is_typing', False)
        logger.info(f'User {user_id} typing status: {is_typing}')
    
    async def _send_status(self, websocket: WebSocket, status: str):
        """发送状态消息"""
        status_message = {
            'type': 'status',
            'status': status,
            'timestamp': datetime.utcnow().isoformat()
        }
        await websocket.send_text(json.dumps(status_message))
    
    async def _send_error(self, websocket: WebSocket, error: str):
        """发送错误消息"""
        error_message = {
            'type': 'error',
            'error': error,
            'timestamp': datetime.utcnow().isoformat()
        }
        await websocket.send_text(json.dumps(error_message))

# 创建全局实例
manager = ConnectionManager()
message_handler = WebSocketMessageHandler(manager)

async def websocket_endpoint(websocket: WebSocket, user_id: int):
    """
    WebSocket端点处理函数
    
    Args:
        websocket: WebSocket连接
        user_id: 用户ID
    """
    await manager.connect(websocket)
    
    try:
        # 认证连接
        await manager.authenticate(websocket, user_id)
        
        # 发送欢迎消息
        welcome_message = {
            'type': 'connected',
            'user_id': user_id,
            'timestamp': datetime.utcnow().isoformat(),
            'message': 'WebSocket连接成功'
        }
        await websocket.send_text(json.dumps(welcome_message))
        
        # 持续接收消息
        while True:
            try:
                # 接收消息
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                # 处理消息
                await message_handler.handle_message(
                    websocket,
                    user_id,
                    message_data
                )
            except WebSocketDisconnect:
                logger.info(f'WebSocket disconnected for user {user_id}')
                break
            except json.JSONDecodeError:
                logger.error('Invalid JSON received')
                await manager.send_personal_message(
                    json.dumps({'type': 'error', 'message': 'Invalid JSON format'}),
                    user_id
                )
            except Exception as e:
                logger.error(f'Error in websocket loop: {str(e)}')
                await manager.send_personal_message(
                    json.dumps({'type': 'error', 'message': str(e)}),
                    user_id
                )
    except Exception as e:
        logger.error(f'WebSocket endpoint error: {str(e)}')
    finally:
        manager.disconnect(user_id)