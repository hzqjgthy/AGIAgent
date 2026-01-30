from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from loguru import logger
import sys
import os
from app.core.config import settings
from app.models.database import init_db, engine
from app.api import auth, chat, documents

# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    level=settings.LOG_LEVEL,
    format='<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>'
)
logger.add(
    settings.LOG_FILE,
    rotation='500 MB',
    retention='10 days',
    level=settings.LOG_LEVEL,
    format='{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}'
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info('🚀 智能客服系统启动中...')
    
    # 创建必要的目录
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    os.makedirs(settings.KNOWLEDGE_BASE_DIR, exist_ok=True)
    os.makedirs('logs', exist_ok=True)
    
    # 初始化数据库
    try:
        init_db()
        logger.info('✅ 数据库初始化成功')
    except Exception as e:
        logger.error(f'❌ 数据库初始化失败: {str(e)}')
    
    # 测试向量数据库连接
    try:
        from app.services.rag.vector_rag import vector_rag_service
        vector_info = vector_rag_service.get_collection_info()
        logger.info(f'✅ 向量数据库连接成功，集合信息: {vector_info}')
    except Exception as e:
        logger.warning(f'⚠️ 向量数据库连接失败: {str(e)}')
    
    # 测试图数据库连接
    try:
        from app.services.graphrag.graph_rag import graph_rag_service
        graph_stats = graph_rag_service.get_statistics()
        logger.info(f'✅ 图数据库连接成功，统计信息: {graph_stats}')
    except Exception as e:
        logger.warning(f'⚠️ 图数据库连接失败: {str(e)}')
    
    logger.info('🎉 智能客服系统启动完成！')
    
    yield
    
    # 关闭时执行
    logger.info('👋 智能客服系统关闭中...')
    try:
        from app.services.graphrag.graph_rag import graph_rag_service
        graph_rag_service.close()
    except:
        pass
    logger.info('✅ 系统已安全关闭')

# 创建FastAPI应用
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description='基于RAG和GraphRAG的智能客服系统',
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f'全局异常: {str(exc)}')
    return JSONResponse(
        status_code=500,
        content={'detail': '服务器内部错误，请稍后重试'}
    )

# 注册路由
app.include_router(auth.router, prefix=f'{settings.API_V1_STR}/auth', tags=['认证'])
app.include_router(chat.router, prefix=f'{settings.API_V1_STR}/chat', tags=['聊天'])
app.include_router(documents.router, prefix=f'{settings.API_V1_STR}/documents', tags=['文档管理'])

# 健康检查
@app.get('/health')
async def health_check():
    """健康检查端点"""
    from app.services.rag.vector_rag import vector_rag_service
    from app.services.graphrag.graph_rag import graph_rag_service
    
    health_status = {
        'status': 'healthy',
        'version': settings.VERSION,
        'database': 'unknown',
        'vector_db': 'unknown',
        'graph_db': 'unknown'
    }
    
    # 检查数据库连接
    try:
        with engine.connect() as conn:
            conn.execute('SELECT 1')
        health_status['database'] = 'connected'
    except Exception as e:
        health_status['database'] = f'error: {str(e)}'
        health_status['status'] = 'degraded'
    
    # 检查向量数据库
    try:
        vector_info = vector_rag_service.get_collection_info()
        health_status['vector_db'] = 'connected'
    except Exception as e:
        health_status['vector_db'] = f'error: {str(e)}'
        health_status['status'] = 'degraded'
    
    # 检查图数据库
    try:
        graph_stats = graph_rag_service.get_statistics()
        health_status['graph_db'] = 'connected'
    except Exception as e:
        health_status['graph_db'] = f'error: {str(e)}'
        health_status['status'] = 'degraded'
    
    return health_status

# 根路径
@app.get('/')
async def root():
    """根路径"""
    return {
        'message': '欢迎使用智能客服系统',
        'version': settings.VERSION,
        'docs': '/docs',
        'health': '/health'
    }

# 系统统计
@app.get(f'{settings.API_V1_STR}/stats')
async def get_system_stats(db = None):
    """获取系统统计信息"""
    from app.models.database import User, Conversation, Message, Document
    
    if db is None:
        from app.models.database import SessionLocal
        db = SessionLocal()
    
    try:
        stats = {
            'total_users': db.query(User).count(),
            'total_conversations': db.query(Conversation).count(),
            'total_messages': db.query(Message).count(),
            'total_documents': db.query(Document).count(),
            'active_users': db.query(User).filter(User.is_active == True).count()
        }
        
        # 添加向量数据库统计
        from app.services.rag.vector_rag import vector_rag_service
        vector_info = vector_rag_service.get_collection_info()
        stats['vector_db_points'] = vector_info.get('points_count', 0)
        
        # 添加图数据库统计
        from app.services.graphrag.graph_rag import graph_rag_service
        graph_stats = graph_rag_service.get_statistics()
        stats['graph_db_entities'] = graph_stats.get('entity_count', 0)
        stats['graph_db_relationships'] = graph_stats.get('relationship_count', 0)
        
        return stats
    finally:
        db.close()

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'app.main:app',
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        log_level=settings.LOG_LEVEL.lower()
    )