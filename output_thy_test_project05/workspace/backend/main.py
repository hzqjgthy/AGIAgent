from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from loguru import logger
import sys
from app.core.config import settings
from app.models.database import init_db
from app.api import chat, documents, knowledge_graph, analytics, auth

# 配置日志
logger.remove()
logger.add(sys.stdout, level=settings.LOG_LEVEL)
logger.add(settings.LOG_FILE, rotation='500 MB', retention='10 days')

@asynccontextmanager
async def lifespan(app: FastAPI):
    '''应用生命周期管理'''
    logger.info('🚀 智能客服系统启动中...')
    
    # 初始化数据库
    try:
        init_db()
        logger.info('✅ 数据库初始化成功')
    except Exception as e:
        logger.warning(f'⚠️  数据库初始化警告: {e}')
    
    yield
    
    logger.info('👋 智能客服系统关闭')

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
app.include_router(auth.router, prefix=f'{settings.API_PREFIX}/auth', tags=['认证'])
app.include_router(chat.router, prefix=f'{settings.API_PREFIX}/chat', tags=['聊天'])
app.include_router(documents.router, prefix=f'{settings.API_PREFIX}/documents', tags=['文档管理'])
app.include_router(knowledge_graph.router, prefix=f'{settings.API_PREFIX}/graph', tags=['知识图谱'])
app.include_router(analytics.router, prefix=f'{settings.API_PREFIX}/analytics', tags=['数据分析'])

@app.get('/')
async def root():
    '''根路径'''
    return {
        'name': settings.APP_NAME,
        'version': settings.APP_VERSION,
        'status': 'running',
        'features': [
            'RAG检索增强生成',
            'GraphRAG知识图谱问答',
            '多模态文档处理',
            '实时对话',
            '数据分析'
        ]
    }

@app.get('/health')
async def health_check():
    '''健康检查'''
    return {'status': 'healthy', 'version': settings.APP_VERSION}

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    '''全局异常处理'''
    logger.error(f'未捕获的异常: {str(exc)}')
    return JSONResponse(
        status_code=500,
        content={'detail': '内部服务器错误', 'error': str(exc)}
    )

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'main:app',
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level='info'
    )