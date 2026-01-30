from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import sys

from .core.config import settings
from .core.database import engine, Base
from .api import auth, conversations, knowledge

# 配置日志
logger.remove()
logger.add(sys.stdout, level='INFO')
logger.add('./logs/app.log', rotation='500 MB', retention='10 days')

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    logger.info('🚀 智能客服系统启动中...')
    
    # 创建数据库表
    try:
        Base.metadata.create_all(bind=engine)
        logger.info('✅ 数据库表创建成功')
    except Exception as e:
        logger.error(f'❌ 数据库表创建失败: {str(e)}')
    
    yield
    
    # 关闭时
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

# 注册路由
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(conversations.router, prefix=settings.API_PREFIX)
app.include_router(knowledge.router, prefix=settings.API_PREFIX)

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
        'api_prefix': settings.API_PREFIX
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'app.main:app',
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level='info'
    )