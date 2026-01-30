from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.api import chat, documents
from app.models.database import init_db
from app.core.config import settings
from loguru import logger
import sys

# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    format='<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>',
    level='INFO'
)

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description='智能客服系统 - 结合RAG和GraphRAG技术的企业级客服解决方案'
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 注册路由
app.include_router(chat.router, prefix=settings.API_PREFIX)
app.include_router(documents.router, prefix=settings.API_PREFIX)

# 静态文件服务（用于前端）
# app.mount('/static', StaticFiles(directory='frontend/build'), name='static')

@app.on_event('startup')
async def startup_event():
    """应用启动事件"""
    logger.info('正在初始化数据库...')
    try:
        init_db()
        logger.info('数据库初始化完成')
    except Exception as e:
        logger.error(f'数据库初始化失败: {str(e)}')
    
    logger.info(f'{settings.APP_NAME} v{settings.APP_VERSION} 启动成功！')
    logger.info('API文档地址: http://localhost:8000/docs')

@app.on_event('shutdown')
async def shutdown_event():
    """应用关闭事件"""
    logger.info('正在关闭应用...')
    # 关闭聊天引擎连接
    from app.api.chat import chat_engine
    chat_engine.close()
    logger.info('应用已关闭')

@app.get('/')
async def root():
    """根路径"""
    return {
        'message': '欢迎使用智能客服系统',
        'version': settings.APP_VERSION,
        'docs': '/docs',
        'api_prefix': settings.API_PREFIX
    }

@app.get('/health')
async def health_check():
    """健康检查"""
    return {
        'status': 'healthy',
        'service': settings.APP_NAME,
        'version': settings.APP_VERSION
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