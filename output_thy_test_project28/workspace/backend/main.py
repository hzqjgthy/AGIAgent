from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from contextlib import asynccontextmanager
import logging
from typing import Optional
from datetime import datetime

from database import get_db, engine, Base
from config import settings
from routers import auth, chat, knowledge, users, analytics

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info('🚀 智能客服系统启动中...')
    
    # 创建数据库表
    try:
        Base.metadata.create_all(bind=engine)
        logger.info('✅ 数据库表创建成功')
    except Exception as e:
        logger.error(f'❌ 数据库表创建失败: {e}')
    
    yield
    
    logger.info('👋 智能客服系统关闭中...')


# 创建FastAPI应用
app = FastAPI(
    title='智能客服系统 API',
    description='基于RAG和GRAPH RAG的智能客服解决方案',
    version='1.0.0',
    lifespan=lifespan
)

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],  # 生产环境应该设置具体的域名
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# 包含路由
app.include_router(auth.router, prefix='/api/v1/auth', tags=['认证'])
app.include_router(chat.router, prefix='/api/v1/chat', tags=['聊天'])
app.include_router(knowledge.router, prefix='/api/v1/knowledge', tags=['知识库'])
app.include_router(users.router, prefix='/api/v1/users', tags=['用户管理'])
app.include_router(analytics.router, prefix='/api/v1/analytics', tags=['数据分析'])


@app.get('/', tags=['根路径'])
async def root():
    """根路径"""
    return {
        'message': '欢迎使用智能客服系统 API',
        'version': '1.0.0',
        'status': 'running',
        'timestamp': datetime.now().isoformat()
    }


@app.get('/health', tags=['健康检查'])
async def health_check(db: Session = Depends(get_db)):
    """健康检查端点"""
    try:
        # 检查数据库连接
        db.execute('SELECT 1')
        return {
            'status': 'healthy',
            'database': 'connected',
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f'健康检查失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail='服务不可用'
        )


@app.get('/api/v1/info', tags=['系统信息'])
async def system_info():
    """系统信息"""
    return {
        'system': '智能客服系统',
        'version': '1.0.0',
        'features': [
            'RAG检索增强生成',
            'GRAPH RAG知识图谱',
            '多轮对话管理',
            '知识库管理',
            '数据分析'
        ],
        'endpoints': {
            'auth': '/api/v1/auth',
            'chat': '/api/v1/chat',
            'knowledge': '/api/v1/knowledge',
            'users': '/api/v1/users',
            'analytics': '/api/v1/analytics'
        }
    }


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(
        'main:app',
        host='0.0.0.0',
        port=8000,
        reload=True,
        log_level='info'
    )