'''
智能客服系统 - FastAPI主应用入口
'''
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from loguru import logger
import sys

# 配置日志
logger.remove()
logger.add(sys.stdout, format='<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>')
logger.add('./logs/app.log', rotation='500 MB', retention='10 days')

# 数据库和模型导入
from database import Base, engine, get_db
from models import User, Conversation, Message, KnowledgeBase, Document

# API路由导入
from api.auth import router as auth_router
from api.chat import router as chat_router
from api.knowledge import router as knowledge_router
from api.admin import router as admin_router
from api.graph import router as graph_router

# RAG和GraphRAG服务导入
from services.rag_service import RAGService
from services.graphrag_service import GraphRAGService
from services.cache_service import CacheService

# 全局服务实例
rag_service = None
graphrag_service = None
cache_service = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    '''应用生命周期管理'''
    global rag_service, graphrag_service, cache_service
    
    logger.info('🚀 启动智能客服系统...')
    
    # 初始化数据库
    logger.info('📊 初始化数据库...')
    Base.metadata.create_all(bind=engine)
    
    # 初始化缓存服务
    logger.info('⚡ 初始化缓存服务...')
    cache_service = CacheService()
    
    # 初始化RAG服务
    logger.info('📚 初始化RAG服务...')
    rag_service = RAGService()
    await rag_service.initialize()
    
    # 初始化GraphRAG服务
    logger.info('🕸️ 初始化GraphRAG服务...')
    graphrag_service = GraphRAGService()
    await graphrag_service.initialize()
    
    logger.info('✅ 系统启动完成！')
    
    yield
    
    # 清理资源
    logger.info('🧹 清理系统资源...')
    if rag_service:
        await rag_service.cleanup()
    if graphrag_service:
        await graphrag_service.cleanup()
    if cache_service:
        await cache_service.close()
    
    logger.info('👋 系统已关闭')

# 创建FastAPI应用
app = FastAPI(
    title='智能客服系统API',
    description='基于RAG和GraphRAG的智能客服系统',
    version='1.0.0',
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f'全局异常: {str(exc)}')
    return JSONResponse(
        status_code=500,
        content={'detail': '服务器内部错误', 'message': str(exc)}
    )

# 注册路由
app.include_router(auth_router, prefix='/api/auth', tags=['认证'])
app.include_router(chat_router, prefix='/api/chat', tags=['聊天'])
app.include_router(knowledge_router, prefix='/api/knowledge', tags=['知识库'])
app.include_router(graph_router, prefix='/api/graph', tags=['知识图谱'])
app.include_router(admin_router, prefix='/api/admin', tags=['管理'])

# 健康检查端点
@app.get('/health')
async def health_check():
    '''健康检查端点'''
    return {
        'status': 'healthy',
        'services': {
            'rag': rag_service is not None,
            'graphrag': graphrag_service is not None,
            'cache': cache_service is not None
        }
    }

# 根路径
@app.get('/')
async def root():
    '''API根路径'''
    return {
        'message': '欢迎使用智能客服系统API',
        'version': '1.0.0',
        'docs': '/docs'
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run('main:app', host='0.0.0.0', port=8000, reload=True)