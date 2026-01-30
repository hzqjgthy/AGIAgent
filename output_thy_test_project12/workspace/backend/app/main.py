from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .core.config import settings
from .api import auth, chat, knowledge
import os

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    description='基于RAG和GraphRAG的智能客服系统',
    version='1.0.0',
    docs_url='/api/docs',
    redoc_url='/api/redoc'
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],  # 生产环境应该设置具体的域名
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 挂载API路由
app.include_router(auth.router, prefix='/api/auth')
app.include_router(chat.router, prefix='/api')
app.include_router(knowledge.router, prefix='/api')

# 创建必要的目录
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs('./chroma_db', exist_ok=True)
os.makedirs('./logs', exist_ok=True)

# 健康检查端点
@app.get('/health')
async def health_check():
    '''健康检查'''
    return {
        'status': 'healthy',
        'app_name': settings.APP_NAME,
        'version': '1.0.0'
    }

# 根路径
@app.get('/')
async def root():
    '''根路径'''
    return {
        'message': '智能客服系统API',
        'version': '1.0.0',
        'docs': '/api/docs'
    }

# 启动事件
@app.on_event('startup')
async def startup_event():
    '''应用启动时的初始化'''
    print(f'🚀 {settings.APP_NAME} 启动中...')
    print(f'📚 API文档地址: http://localhost:8000/api/docs')
    print(f'🔧 健康检查: http://localhost:8000/health')

# 关闭事件
@app.on_event('shutdown')
async def shutdown_event():
    '''应用关闭时的清理'''
    print(f'👋 {settings.APP_NAME} 正在关闭...')

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'app.main:app',
        host='0.0.0.0',
        port=8000,
        reload=True
    )