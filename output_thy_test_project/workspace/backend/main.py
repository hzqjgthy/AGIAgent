from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api import chat, documents
from app.models.database import engine, Base
from loguru import logger
import sys

# 配置日志
logger.remove()
logger.add(sys.stdout, format='<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>')
logger.add('logs/app.log', rotation='500 MB', retention='10 days')

# 创建数据库表
Base.metadata.create_all(bind=engine)

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description='智能客服系统 - 基于RAG和GraphRAG的全栈解决方案'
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
app.include_router(chat.router, prefix=settings.API_PREFIX)
app.include_router(documents.router, prefix=settings.API_PREFIX)


@app.on_event('startup')
async def startup_event():
    """应用启动事件"""
    logger.info(f'{settings.APP_NAME} v{settings.APP_VERSION} 启动中...')
    logger.info(f'API地址: http://{settings.HOST}:{settings.PORT}{settings.API_PREFIX}')


@app.on_event('shutdown')
async def shutdown_event():
    """应用关闭事件"""
    logger.info('应用关闭中...')


@app.get('/')
async def root():
    """根路径"""
    return {
        'app': settings.APP_NAME,
        'version': settings.APP_VERSION,
        'status': 'running',
        'docs': '/docs',
        'api': settings.API_PREFIX
    }


@app.get('/health')
async def health_check():
    """健康检查"""
    return {'status': 'healthy'}


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'main:app',
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level='info'
    )