"""
FastAPI主应用
智能客服系统后端入口
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
from .core.config import settings
from .core.database import init_db
from .api import auth, qa

# 配置日志
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(settings.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info('=' * 50)
    logger.info(f'启动 {settings.APP_NAME} v{settings.APP_VERSION}')
    logger.info('=' * 50)
    
    # 初始化数据库
    try:
        init_db()
        logger.info('数据库初始化成功')
    except Exception as e:
        logger.error(f'数据库初始化失败: {e}')
    
    yield
    
    # 关闭时执行
    logger.info('应用关闭')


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
    """健康检查端点"""
    return {
        'status': 'healthy',
        'app': settings.APP_NAME,
        'version': settings.APP_VERSION
    }


# 根路径
@app.get('/')
async def root():
    """根路径"""
    return {
        'message': '欢迎使用智能客服系统API',
        'version': settings.APP_VERSION,
        'docs': '/docs'
    }


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理器"""
    logger.error(f'未处理的异常: {exc}', exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            'detail': '服务器内部错误',
            'error': str(exc) if settings.DEBUG else '请联系管理员'
        }
    )


# 注册路由
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(qa.router, prefix=settings.API_V1_PREFIX)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'main:app',
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )