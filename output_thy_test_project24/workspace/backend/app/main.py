"""
智能客服系统 - FastAPI主应用
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import sys

from app.core.config import settings
from app.db.database import engine, Base
from app.api.routes import chat, knowledge_base, graph

# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    format='<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>',
    level='INFO'
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info('🚀 智能客服系统启动中...')
    
    # 创建数据库表
    try:
        Base.metadata.create_all(bind=engine)
        logger.info('✅ 数据库表创建成功')
    except Exception as e:
        logger.error(f'❌ 数据库初始化失败: {str(e)}')
    
    yield
    
    logger.info('👋 智能客服系统关闭中...')


# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description='基于RAG和GraphRAG的智能客服系统',
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)


# 健康检查
@app.get('/health')
async def health_check():
    """健康检查接口"""
    return {
        'status': 'healthy',
        'app_name': settings.APP_NAME,
        'version': settings.APP_VERSION
    }


# 根路径
@app.get('/')
async def root():
    """根路径"""
    return {
        'message': '欢迎使用智能客服系统',
        'version': settings.APP_VERSION,
        'docs': '/docs',
        'health': '/health'
    }


# 注册路由
app.include_router(chat.router)
app.include_router(knowledge_base.router)
app.include_router(graph.router)


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理器"""
    logger.error(f'全局异常: {str(exc)}')
    return HTTPException(
        status_code=500,
        detail=f'服务器内部错误: {str(exc)}'
    )


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'app.main:app',
        host='0.0.0.0',
        port=8000,
        reload=settings.DEBUG,
        log_level='info'
    )