"""
智能客服系统 - FastAPI主应用入口
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
from typing import List
import json

from app.core.config import settings
from app.core.logging_config import setup_logging
from app.api.routers import chat, knowledge, admin, health
from app.services.websocket_manager import WebSocketManager

# 设置日志
setup_logging()
logger = logging.getLogger(__name__)

# WebSocket连接管理器
websocket_manager = WebSocketManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info('🚀 智能客服系统启动中...')
    # 启动时初始化
    logger.info('✅ 系统初始化完成')
    yield
    # 关闭时清理
    logger.info('👋 智能客服系统关闭中...')

# 创建FastAPI应用
app = FastAPI(
    title='智能客服系统',
    description='基于RAG和GraphRAG的智能客服解决方案',
    version='1.0.0',
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],  # 生产环境应限制具体域名
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 注册路由
app.include_router(health.router, prefix='/api/health', tags=['健康检查'])
app.include_router(chat.router, prefix='/api/chat', tags=['聊天'])
app.include_router(knowledge.router, prefix='/api/knowledge', tags=['知识库'])
app.include_router(admin.router, prefix='/api/admin', tags=['管理'])

# WebSocket端点
@app.websocket('/ws/chat/{client_id}')
async def websocket_chat(websocket: WebSocket, client_id: str):
    """WebSocket聊天连接"""
    await websocket_manager.connect(websocket, client_id)
    logger.info(f'客户端 {client_id} 已连接')
    
    try:
        while True:
            # 接收消息
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            logger.info(f'收到来自 {client_id} 的消息: {message_data}')
            
            # 处理消息（这里会调用RAG/GraphRAG服务）
            from app.services.chat_service import ChatService
            chat_service = ChatService()
            
            response = await chat_service.process_message(
                client_id=client_id,
                message=message_data.get('message', ''),
                use_graphrag=message_data.get('use_graphrag', False)
            )
            
            # 发送响应
            await websocket_manager.send_message(
                websocket,
                {
                    'type': 'response',
                    'client_id': client_id,
                    'data': response
                }
            )
            
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket, client_id)
        logger.info(f'客户端 {client_id} 已断开连接')
    except Exception as e:
        logger.error(f'WebSocket错误: {str(e)}')
        websocket_manager.disconnect(websocket, client_id)

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f'全局异常: {str(exc)}')
    return JSONResponse(
        status_code=500,
        content={'detail': '服务器内部错误'}
    )

# 根路径
@app.get('/')
async def root():
    return {
        'message': '智能客服系统API',
        'version': '1.0.0',
        'status': 'running',
        'features': {
            'rag': '检索增强生成',
            'graphrag': '图检索增强生成',
            'websocket': '实时通信',
            'knowledge_base': '知识库管理'
        }
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'main:app',
        host='0.0.0.0',
        port=8000,
        reload=True,
        log_level='info'
    )