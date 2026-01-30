"""
智能客服系统 - FastAPI主应用
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from loguru import logger
import sys

from app.core.config import settings
from app.db.database import engine, Base
from app.api.v1.api import api_router


# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    colorize=True,
    format='<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>'
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info('🚀 智能客服系统启动中...')
    
    # 创建数据库表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # 初始化向量数据库
    from app.services.rag.vector_store import VectorStoreService
    vector_store = VectorStoreService()
    await vector_store.initialize()
    
    # 初始化图数据库
    from app.services.graph_rag.neo4j_service import Neo4jService
    neo4j_service = Neo4jService()
    await neo4j_service.initialize()
    
    logger.info('✅ 智能客服系统启动完成!')
    yield
    
    logger.info('👋 智能客服系统关闭中...')
    # 清理资源
    await engine.dispose()
    logger.info('✅ 系统已安全关闭')


# 创建FastAPI应用
app = FastAPI(
    title='智能客服系统 API',
    description='基于RAG和GRAPH RAG的智能客服系统',
    version='1.0.0',
    docs_url='/api/docs',
    redoc_url='/api/redoc',
    openapi_url='/api/openapi.json',
    lifespan=lifespan
)


# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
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
        'service': '智能客服系统',
        'version': '1.0.0'
    }


# 包含API路由
app.include_router(api_router, prefix='/api/v1')


# 根路径
@app.get('/')
async def root():
    """根路径"""
    return {
        'message': '欢迎使用智能客服系统 API',
        'docs': '/api/docs',
        'version': '1.0.0'
    }


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'app.main:app',
        host='0.0.0.0',
        port=8000,
        reload=True
    )