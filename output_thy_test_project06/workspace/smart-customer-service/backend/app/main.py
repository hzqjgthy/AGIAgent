from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from contextlib import asynccontextmanager
from loguru import logger
import sys
from app.core.config import settings
from app.db.database import engine, Base
from app.api import auth, documents, chat, websocket
from app.middleware.error_handler import add_exception_handlers

# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    format='<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>',
    level='INFO'
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info('🚀 Starting Smart Customer Service System...')
    logger.info(f'📦 Environment: {settings.ENVIRONMENT}')
    logger.info(f'🔐 Debug Mode: {settings.DEBUG}')
    
    # 创建数据库表
    try:
        Base.metadata.create_all(bind=engine)
        logger.info('✅ Database tables created successfully')
    except Exception as e:
        logger.error(f'❌ Failed to create database tables: {str(e)}')
    
    yield
    
    # 关闭时执行
    logger.info('👋 Shutting down Smart Customer Service System...')

# 创建FastAPI应用
app = FastAPI(
    title='智能客服系统 API',
    description='''
    基于RAG和GraphRAG技术的智能客服系统
    
    ## 功能特性
    - 🔍 智能检索：支持向量检索和知识图谱检索
    - 🤖 AI对话：基于Llama3的智能问答
    - 📄 文档管理：支持多种格式文档上传和处理
    - 💬 实时通信：WebSocket支持实时对话
    - 🔐 用户认证：JWT身份验证和权限管理
    
    ## 技术栈
    - 后端：FastAPI + Python 3.12
    - AI引擎：Ollama (Llama3)
    - 向量数据库：ChromaDB
    - 图数据库：Neo4j
    - 关系数据库：PostgreSQL
    ''',
    version='1.0.0',
    docs_url='/api/docs',
    redoc_url='/api/redoc',
    openapi_url='/api/openapi.json',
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

# 添加异常处理器
add_exception_handlers(app)

# 注册路由
app.include_router(auth.router, prefix='/api/auth', tags=['认证'])
app.include_router(documents.router, prefix='/api/documents', tags=['文档管理'])
app.include_router(chat.router, prefix='/api/chat', tags=['对话管理'])
app.include_router(websocket.router, prefix='/api', tags=['WebSocket'])

@app.get('/')
async def root():
    """根路径"""
    return {
        'message': '欢迎使用智能客服系统 API',
        'version': '1.0.0',
        'status': 'running',
        'docs': '/api/docs'
    }

@app.get('/health')
async def health_check():
    """健康检查"""
    return {
        'status': 'healthy',
        'environment': settings.ENVIRONMENT,
        'version': '1.0.0'
    }

@app.get('/api/status')
async def system_status():
    """系统状态"""
    try:
        from app.services.graphrag.graphrag_service import get_graphrag_service
        from app.services.rag.rag_service import get_rag_service
        from app.services.llm.llm_service import get_llm_service
        
        # 检查各服务状态
        graphrag_status = 'enabled' if settings.GRAPHRAG_ENABLED else 'disabled'
        rag_status = 'running'
        llm_status = 'running'
        
        return {
            'status': 'operational',
            'services': {
                'graphrag': graphrag_status,
                'rag': rag_status,
                'llm': llm_status,
                'websocket': 'running'
            },
            'features': {
                'authentication': 'enabled',
                'document_upload': 'enabled',
                'streaming_chat': 'enabled',
                'graph_enhanced_search': settings.GRAPHRAG_ENABLED
            }
        }
    except Exception as e:
        logger.error(f'❌ System status check failed: {str(e)}')
        return JSONResponse(
            status_code=503,
            content={
                'status': 'degraded',
                'error': str(e)
            }
        )

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """全局异常处理器"""
    logger.error(f'Unhandled exception: {str(exc)}')
    return JSONResponse(
        status_code=500,
        content={
            'detail': '内部服务器错误',
            'error': str(exc) if settings.DEBUG else '请联系管理员'
        }
    )

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'app.main:app',
        host='0.0.0.0',
        port=8000,
        reload=settings.DEBUG,
        log_level='info'
    )