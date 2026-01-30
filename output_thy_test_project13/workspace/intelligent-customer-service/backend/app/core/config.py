"""
配置管理模块
读取环境变量和配置文件
"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置类"""
    
    # 基础配置
    PROJECT_NAME: str = "智能客服系统"
    VERSION: str = "1.0.0"
    DEBUG: bool = True
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = Field(
        default="postgresql://admin:secure_password_123@localhost:5432/customer_service"
    )
    
    # Redis配置
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    
    # Neo4j配置（GraphRAG）
    NEO4J_URI: str = Field(default="bolt://localhost:7687")
    NEO4J_USER: str = Field(default="neo4j")
    NEO4J_PASSWORD: str = Field(default="graphrag_password_123")
    
    # Milvus配置（RAG向量数据库）
    MILVUS_HOST: str = Field(default="localhost")
    MILVUS_PORT: int = Field(default=19530)
    MILVUS_COLLECTION_NAME: str = "customer_service_embeddings"
    
    # OpenAI配置
    OPENAI_API_KEY: str = Field(default="")
    OPENAI_MODEL: str = Field(default="gpt-3.5-turbo")
    OPENAI_EMBEDDING_MODEL: str = Field(default="text-embedding-ada-002")
    
    # JWT配置
    SECRET_KEY: str = Field(default="your-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS配置
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost",
    ]
    
    # 文件上传配置
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB
    UPLOAD_DIR: str = "uploads"
    ALLOWED_FILE_TYPES: List[str] = [
        ".pdf", ".doc", ".docx", ".txt", ".md", 
        ".ppt", ".pptx", ".xls", ".xlsx"
    ]
    
    # RAG配置
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 5
    SIMILARITY_THRESHOLD: float = 0.7
    
    # GraphRAG配置
    GRAPH_MAX_DEPTH: int = 3
    GRAPH_MAX_NODES: int = 20
    
    # 缓存配置
    CACHE_TTL: int = 3600  # 1小时
    
    # 分页配置
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    
    # Celery配置
    CELERY_BROKER_URL: str = Field(default="redis://localhost:6379/1")
    CELERY_RESULT_BACKEND: str = Field(default="redis://localhost:6379/2")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# 创建全局设置实例
settings = Settings()