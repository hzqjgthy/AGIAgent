"""
智能客服系统 - 主应用入口
"""
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from loguru import logger

# 添加项目根目录到路径
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from app.core.config import settings
from app.models.database import init_db, engine, SessionLocal
from app.api import auth, chat, documents
from app.services.rag.vector_rag import vector_rag_service
from app.services.graphrag.graph_rag import graph_rag_service


# 配置日志
log_path = ROOT / "logs"
log_path.mkdir(exist_ok=True)
logger.add(
    log_path / "app_{time}.log",
    rotation="500 MB",
    retention="10 days",
    level="INFO"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("=" * 50)
    logger.info("智能客服系统启动中...")
    logger.info(f"项目名称: {settings.PROJECT_NAME}")
    logger.info(f"环境: {'开发' if settings.DEBUG else '生产'}")
    logger.info(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 创建必要的目录
    (ROOT / "data" / "uploads").mkdir(parents=True, exist_ok=True)
    (ROOT / "data" / "knowledge_base").mkdir(parents=True, exist_ok=True)
    (ROOT / "logs").mkdir(parents=True, exist_ok=True)
    
    # 初始化数据库
    try:
        init_db()
        logger.success("✓ PostgreSQL 数据库初始化成功")
    except Exception as e:
        logger.error(f"✗ PostgreSQL 数据库初始化失败: {e}")
    
    # 初始化向量数据库
    try:
        vector_rag_service._create_collection()
        logger.success("✓ Qdrant 向量数据库连接成功")
    except Exception as e:
        logger.warning(f"✗ Qdrant 向量数据库连接失败: {e}")
    
    # 初始化图数据库
    try:
        with graph_rag_service.driver.session() as session:
            session.run("RETURN 1")
        logger.success("✓ Neo4j 图数据库连接成功")
    except Exception as e:
        logger.warning(f"✗ Neo4j 图数据库连接失败: {e}")
    
    logger.success("=" * 50)
    logger.info("系统启动完成！")
    
    yield
    
    # 关闭时执行
    logger.info("系统正在关闭...")
    graph_rag_service.close()
    logger.info("系统已安全关闭")


# 创建FastAPI应用
app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="基于 RAG + GraphRAG 的智能客服系统",
    lifespan=lifespan,
)


# CORS中间件配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 全局异常处理
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """处理HTTP异常"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """处理请求验证异常"""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors(), "body": exc.body},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """处理所有未捕获的异常"""
    logger.error(f"未处理的异常: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "内部服务器错误"},
    )


# 注册路由
app.include_router(auth.router, prefix=settings.API_V1_STR, tags=["认证"])
app.include_router(chat.router, prefix=settings.API_V1_STR, tags=["聊天"])
app.include_router(documents.router, prefix=settings.API_V1_STR, tags=["文档管理"])


# 根路径
@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "智能客服系统 API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


# 健康检查端点
@app.get("/health")
async def health_check():
    """系统健康检查"""
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "services": {}
    }
    
    # 检查PostgreSQL
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        health_status["services"]["postgres"] = "connected"
    except Exception as e:
        health_status["services"]["postgres"] = f"disconnected: {str(e)}"
        health_status["status"] = "degraded"
    
    # 检查Qdrant
    try:
        collections = vector_rag_service.client.get_collections()
        health_status["services"]["qdrant"] = "connected"
    except Exception as e:
        health_status["services"]["qdrant"] = f"disconnected: {str(e)}"
        health_status["status"] = "degraded"
    
    # 检查Neo4j
    try:
        with graph_rag_service.driver.session() as session:
            session.run("RETURN 1")
        health_status["services"]["neo4j"] = "connected"
    except Exception as e:
        health_status["services"]["neo4j"] = f"disconnected: {str(e)}"
        health_status["status"] = "degraded"
    
    return health_status


# 系统信息端点
@app.get("/info")
async def system_info():
    """获取系统信息"""
    return {
        "project_name": settings.PROJECT_NAME,
        "version": "1.0.0",
        "environment": "development" if settings.DEBUG else "production",
        "rag_config": {
            "chunk_size": settings.CHUNK_SIZE,
            "top_k": settings.TOP_K,
            "score_threshold": settings.SCORE_THRESHOLD,
            "temperature": settings.TEMPERATURE,
        },
        "features": {
            "vector_rag": True,
            "graph_rag": True,
            "hybrid_rag": True,
            "llm_integration": bool(settings.OPENAI_API_KEY),
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )