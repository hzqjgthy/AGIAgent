"""
API路由汇总
"""

from fastapi import APIRouter
from app.api.v1.endpoints import auth, documents, conversations, chat, knowledge

api_router = APIRouter()

# 认证相关路由
api_router.include_router(auth.router, prefix='/auth', tags=['认证'])

# 文档管理路由
api_router.include_router(documents.router, prefix='/documents', tags=['文档管理'])

# 对话管理路由
api_router.include_router(conversations.router, prefix='/conversations', tags=['对话管理'])

# 聊天路由
api_router.include_router(chat.router, prefix='/chat', tags=['智能问答'])

# 知识库路由
api_router.include_router(knowledge.router, prefix='/knowledge', tags=['知识库'])