"""
智能客服系统 - 主应用入口
FastAPI应用程序配置和启动
"""

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import logging
from datetime import datetime
import uvicorn

from app.core.config import settings
from app.core.logging_config import setup_logging
from app.database.database import engine, Base
from app.api import (
    auth,
    users,
    knowledge_base,
    documents,
    conversations,
    rag,
    graphrag,
    tickets,
    analytics,
    health
)

# 设置日志
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("=" * 80)
    logger.info("智能客服系统启动中...")
    logger.info("=" * 80)
    
    # 启动时执行
    try:
        # 创建数据库表
        logger.info("正在初始化数据库...")
        Base.metadata.create_all(bind=engine)
        logger.info("数据库初始化完成")
        
        # 初始化RAG系统
        from app.rag.rag_engine import RAGEngine
        logger.info("正在初始化RAG引擎...")
        rag_engine = RAGEngine()
        await rag_engine.initialize()
        app.state.rag_engine = rag_engine
        logger.info("RAG引擎初始化完成")
        
        # 初始化GraphRAG系统
        from app.graphrag.graph_engine import GraphRAGEngine
        logger.info("正在初始化GraphRAG引擎...")
        graph_engine = GraphRAGEngine()
        await graph_engine.initialize()
        app.state.graph_engine = graph_engine
        logger.info("GraphRAG引擎初始化完成")
        
        logger.info("系统启动完成！")
        logger.info(f"API文档地址: http://localhost:{settings.PORT}/docs")
        logger.info(f"API地址: http://localhost:{settings.PORT}/api")
        
    except Exception as e:
        logger.error(f"系统启动失败: {str(e)}", exc_info=True)
        raise
    
    yield
    
    # 关闭时执行
    logger.info("系统正在关闭...")
    try:
        if hasattr(app.state, 'rag_engine'):
            await app.state.rag_engine.close()
        if hasattr(app.state, 'graph_engine'):
            await app.state.graph_engine.close()
        logger.info("系统已安全关闭")
    except Exception as e:
        logger.error(f"关闭系统时出错: {str(e)}", exc_info=True)


# 创建FastAPI应用
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="""
    ## 智能客服系统 API
    
    基于RAG和GraphRAG技术的企业级智能客服系统，提供以下功能：
    
    * **智能问答**: 结合RAG和GraphRAG的智能问答系统
    * **知识库管理**: 支持多种文档格式的知识库管理
    * **对话管理**: 多轮对话会话管理
    * **工单系统**: 完整的工单管理流程
    * **数据分析**: 全面的数据分析和可视化
    
    ### 技术栈
    - 后端: FastAPI + Python 3.12
    - 数据库: PostgreSQL + Neo4j + Milvus
    - AI/ML: LangChain + OpenAI
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZip压缩中间件
app.add_middleware(GZipMiddleware, minimum_size=1000)


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"全局异常: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "内部服务器错误",
            "message": str(exc) if settings.DEBUG else "服务器处理请求时发生错误"
        }
    )


# 请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = datetime.now()
    
    # 记录请求
    logger.info(f"请求: {request.method} {request.url.path}")
    
    try:
        response = await call_next(request)
        
        # 计算处理时间
        process_time = (datetime.now() - start_time).total_seconds()
        response.headers["X-Process-Time"] = str(process_time)
        
        # 记录响应
        logger.info(
            f"响应: {request.method} {request.url.path} - "
            f"状态码: {response.status_code} - "
            f"处理时间: {process_time:.3f}s"
        )
        
        return response
        
    except Exception as e:
        process_time = (datetime.now() - start_time).total_seconds()
        logger.error(
            f"请求失败: {request.method} {request.url.path} - "
            f"错误: {str(e)} - "
            f"处理时间: {process_time:.3f}s",
            exc_info=True
        )
        raise


# 注册路由
app.include_router(auth.router, prefix="/api/auth", tags=["认证"])
app.include_router(users.router, prefix="/api/users", tags=["用户管理"])
app.include_router(knowledge_base.router, prefix="/api/knowledge-bases", tags=["知识库"])
app.include_router(documents.router, prefix="/api/documents", tags=["文档管理"])
app.include_router(conversations.router, prefix="/api/conversations", tags=["对话管理"])
app.include_router(rag.router, prefix="/api/rag", tags=["RAG问答"])
app.include_router(graphrag.router, prefix="/api/graphrag", tags=["GraphRAG问答"])
app.include_router(tickets.router, prefix="/api/tickets", tags=["工单系统"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["数据分析"])
app.include_router(health.router, prefix="/api/health", tags=["健康检查"])


# 根路径
@app.get("/", tags=["根路径"])
async def root():
    """API根路径，返回系统信息"""
    return {
        "message": "智能客服系统 API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "redoc": "/redoc"
    }


# 健康检查端点
@app.get("/health", tags=["健康检查"])
async def health_check():
    """健康检查端点"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )