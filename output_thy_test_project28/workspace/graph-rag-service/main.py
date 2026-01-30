from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from typing import Optional
from datetime import datetime

from config import settings
from routers import graph, entities, relationships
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
    logger.info('🕸️ GraphRAG服务启动中...')
    
    # 创建数据库表
    try:
        Base.metadata.create_all(bind=engine)
        logger.info('✅ 数据库表创建成功')
    except Exception as e:
        logger.error(f'❌ 数据库表创建失败: {e}')
    
    # 初始化Neo4j连接
    try:
        from utils import get_neo4j_driver
        driver = get_neo4j_driver()
        logger.info('✅ Neo4j连接成功')
    except Exception as e:
        logger.error(f'❌ Neo4j连接失败: {e}')
    
    yield
    
    logger.info('👋 GraphRAG服务关闭中...')


# 创建FastAPI应用
app = FastAPI(
    title='GraphRAG服务 API',
    description='基于知识图谱的检索增强生成服务',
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
app.include_router(graph.router, prefix='/api/v1/graph', tags=['知识图谱'])
app.include_router(entities.router, prefix='/api/v1/entities', tags=['实体管理'])
app.include_router(relationships.router, prefix='/api/v1/relationships', tags=['关系管理'])


@app.get('/', tags=['根路径'])
async def root():
    """根路径"""
    return {
        'service': 'GraphRAG服务',
        'version': '1.0.0',
        'status': 'running',
        'timestamp': datetime.now().isoformat()
    }


@app.get('/health', tags=['健康检查'])
async def health_check():
    """健康检查端点"""
    try:
        from utils import get_neo4j_driver
        driver = get_neo4j_driver()
        
        # 验证连接
        with driver.session() as session:
            result = session.run('RETURN 1 AS test')
            result.single()
        
        return {
            'status': 'healthy',
            'neo4j': 'connected',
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