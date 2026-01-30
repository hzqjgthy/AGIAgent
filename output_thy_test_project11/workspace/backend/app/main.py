from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import uvicorn

from backend.app.core.config import settings
from backend.app.api.v1 import chat, knowledge
from backend.app.models.database import engine, Base

# 创建数据库表
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时创建表
    Base.metadata.create_all(bind=engine)
    yield
    # 关闭时的清理工作
    pass

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description='智能客服系统 - 基于RAG和GraphRAG的企业级客服解决方案',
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
app.include_router(
    chat.router,
    prefix=f'{settings.API_V1_PREFIX}/chat',
    tags=['chat']
)

app.include_router(
    knowledge.router,
    prefix=f'{settings.API_V1_PREFIX}/knowledge',
    tags=['knowledge']
)

# 健康检查
@app.get('/health')
async def health_check():
    return {
        'status': 'healthy',
        'app_name': settings.APP_NAME,
        'version': settings.APP_VERSION
    }

# 根路径
@app.get('/')
async def root():
    return {
        'message': '欢迎使用智能客服系统API',
        'version': settings.APP_VERSION,
        'docs': '/docs',
        'api_prefix': settings.API_V1_PREFIX
    }

# 启动开发服务器
if __name__ == '__main__':
    uvicorn.run(
        'backend.app.main:app',
        host='0.0.0.0',
        port=8000,
        reload=settings.DEBUG
    )