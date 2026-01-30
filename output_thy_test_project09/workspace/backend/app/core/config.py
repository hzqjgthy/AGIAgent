"""
应用配置模块
加载和管理所有环境变量和配置
"""
import os
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置类"""
    
    # 应用基础配置
    APP_NAME: str = "智能客服系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = Field(
        default="your-secret-key-change-in-production",
        description="JWT密钥"
    )
    
    # API配置
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_PORT: int = 8000
    FRONTEND_PORT: int = 3000
    
    # CORS配置
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
    ]
    
    # 数据库配置
    DATABASE_URL: str = Field(
        default="postgresql://admin:password@localhost:5432/customer_service",
        description="PostgreSQL数据库连接URL"
    )
    
    # Neo4j配置
    NEO4J_URI: str = Field(
        default="bolt://localhost:7687",
        description="Neo4j连接URI"
    )
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"
    
    # ChromaDB配置
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8000
    CHROMA_TOKEN: Optional[str] = None
    
    # Redis配置
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_PASSWORD: Optional[str] = None
    
    # OpenAI配置
    OPENAI_API_KEY: str = Field(
        default="",
        description="OpenAI API密钥"
    )
    OPENAI_API_BASE: str = Field(
        default="https://api.openai.com/v1",
        description="OpenAI API基础URL"
    )
    OPENAI_MODEL: str = Field(
        default="gpt-4",
        description="使用的LLM模型"
    )
    OPENAI_EMBEDDING_MODEL: str = Field(
        default="text-embedding-ada-002",
        description="嵌入模型"
    )
    
    # RAG配置
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 5
    SIMILARITY_THRESHOLD: float = 0.7
    
    # GraphRAG配置
    GRAPH_MAX_DEPTH: int = 3
    GRAPH_MAX_NODES: int = 20
    ENTITY_EXTRACTION_BATCH_SIZE: int = 10
    
    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_FILE_TYPES: List[str] = [
        ".pdf", ".txt", ".md", ".docx", ".csv", ".json"
    ]
    UPLOAD_DIR: str = "uploads"
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    
    # 限流配置
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60
    
    # JWT配置
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7天
    ALGORITHM: str = "HS256"
    
    # 会话配置
    SESSION_TIMEOUT: int = 1800  # 30分钟
    
    # 缓存配置
    CACHE_TTL: int = 3600  # 1小时
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# 创建全局配置实例
settings = Settings()


def get_settings() -> Settings:
    """
    获取配置实例
    用于依赖注入
    """
    return settings