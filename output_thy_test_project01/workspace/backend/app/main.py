from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
from loguru import logger
import sys

from app.core.config import settings
from app.core.database import engine, get_db, init_db
from app.api import auth, documents, conversations, knowledge_bases, chat

# 配置日志
logger.remove()
logger.add(sys.stdout, level='INFO')
logger.add(f'{settings.LOGS_DIR}/app.log', rotation='10 MB', retention='7 days')

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info('Starting application...')
    # 初始化数据库
    await init_db()
    logger.info('Database initialized')
    yield
    logger.info('Shutting down application...')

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
app.include_router(
    auth.router,
    prefix=f'{settings.API_PREFIX}/auth',
    tags=['认证']
)

app.include_router(
    documents.router,
    prefix=f'{settings.API_PREFIX}/documents',
    tags=['文档管理']
)

app.include_router(
    knowledge_bases.router,
    prefix=f'{settings.API_PREFIX}/knowledge-bases',
    tags=['知识库']
)

app.include_router(
    conversations.router,
    prefix=f'{settings.API_PREFIX}/conversations',
    tags=['对话管理']
)

app.include_router(
    chat.router,
    prefix=f'{settings.API_PREFIX}/chat',
    tags=['智能对话']
)

@app.get('/')
async def root():
    """根路径"""
    return {
        'message': '欢迎使用智能客服系统',
        'version': settings.APP_VERSION,
        'docs': '/docs'
    }

@app.get('/health')
async def health_check():
    """健康检查"""
    return {'status': 'healthy'}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'app.main:app',
        host='0.0.0.0',
        port=8000,
        reload=settings.DEBUG
    )