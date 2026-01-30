from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from loguru import logger
import sys

from config import settings
from api import documents, chat, knowledge_graph, health

# 配置日志
logger.remove()
logger.add(sys.stdout, level='INFO')
logger.add('./logs/app.log', rotation='500 MB', retention='10 days')

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description='基于RAG和GraphRAG的智能客服系统',
    docs_url='/api/docs',
    redoc_url='/api/redoc'
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 挂载静态文件
app.mount('/static', StaticFiles(directory='static'), name='static')

# 注册路由
app.include_router(health.router, prefix='/api/health', tags=['健康检查'])
app.include_router(documents.router, prefix='/api/documents', tags=['文档管理'])
app.include_router(chat.router, prefix='/api/chat', tags=['智能对话'])
app.include_router(knowledge_graph.router, prefix='/api/graph', tags=['知识图谱'])

@app.on_event('startup')
async def startup_event():
    '''应用启动时的初始化操作'''
    logger.info(f'{settings.APP_NAME} v{settings.APP_VERSION} 启动中...')
    logger.info('正在初始化数据库连接...')
    logger.info('正在加载向量数据库...')
    logger.info('正在连接图数据库...')
    logger.info('✅ 应用启动完成！')

@app.on_event('shutdown')
async def shutdown_event():
    '''应用关闭时的清理操作'''
    logger.info('正在关闭应用...')
    logger.info('✅ 应用已关闭')

@app.get('/')
async def root():
    '''根路径'''
    return {
        'message': '欢迎使用智能客服系统',
        'version': settings.APP_VERSION,
        'docs': '/api/docs'
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'main:app',
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level='info'
    )