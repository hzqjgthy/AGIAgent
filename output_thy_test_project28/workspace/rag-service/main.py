from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from typing import Optional
from datetime import datetime

from config import settings
from routers import rag, documents, embedding
from database import get_db, engine, Base

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info('🔍 RAG服务启动中...')
    
    # 创建数据库表
    try:
        Base.metadata.create_all(bind=engine)
        logger.info('✅ 数据库表创建成功')
    except Exception as e:
        logger.error(f'❌ 数据库表创建失败: {e}')
    
    # 初始化向量数据库
    try:
        from utils import get_chroma_client
        client = get_chroma_client()
        logger.info('✅ ChromaDB连接成功')
    except Exception as e:
        logger.error(f'❌ ChromaDB连接失败: {e}')
    
    yield
    
    logger.info('👋 RAG服务关闭中...')


# 创建FastAPI应用
app = FastAPI(
    title='RAG服务 API',
    description='检索增强生成服务',
    version='1.0.0',
    lifespan=lifespan
)

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 包含路由
app.include_router(rag.router, prefix='/api/v1/rag', tags=['RAG检索'])
app.include_router(documents.router, prefix='/api/v1/documents', tags=['文档处理'])
app.include_router(embedding.router, prefix='/api/v1/embedding', tags=['向量化'])


@app.get('/', tags=['根路径'])
async def root():
    """根路径"""
    return {
        'service': 'RAG服务',
        'version': '1.0.0',
        'status': 'running',
        'timestamp': datetime.now().isoformat()
    }


@app.get('/health', tags=['健康检查'])
async def health_check():
    """健康检查端点"""
    try:
        from utils import get_chroma_client
        client = get_chroma_client()
        # 简单的ping检查
        collections = client.list_collections()
        
        return {
            'status': 'healthy',
            'chromadb': 'connected',
            'collections': len(collections),
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f'健康检查失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail='服务不可用'
        )


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'main:app',
        host='0.0.0.0',
        port=8000,
        reload=True,
        log_level='info'
    )