"""
系统配置模块
"""

from pydantic_settings import BaseSettings
from typing import List, Optional
import os
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置类"""
    
    # 应用基本信息
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    API_PREFIX: str = '/api/v1'
    
    # 服务器配置
    HOST: str = '0.0.0.0'
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = os.getenv(
        'DATABASE_URL',
        'postgresql+asyncpg://csuser:cspass@localhost:5432/customerservice'
    )
    
    # Neo4j图数据库配置
    NEO4J_URI: str = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    NEO4J_USER: str = os.getenv('NEO4J_USER', 'neo4j')
    NEO4J_PASSWORD: str = os.getenv('NEO4J_PASSWORD', 'password')
    
    # Redis配置
    REDIS_URL: str = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    
    # MinIO对象存储配置
    MINIO_ENDPOINT: str = os.getenv('MINIO_ENDPOINT', 'localhost:9000')
    MINIO_ACCESS_KEY: str = os.getenv('MINIO_ACCESS_KEY', 'minioadmin')
    MINIO_SECRET_KEY: str = os.getenv('MINIO_SECRET_KEY', 'minioadmin')
    MINIO_BUCKET: str = 'cs-documents'
    
    # ChromaDB向量数据库配置
    CHROMA_HOST: str = os.getenv('CHROMA_HOST', 'localhost')
    CHROMA_PORT: int = int(os.getenv('CHROMA_PORT', '8001'))
    CHROMA_COLLECTION: str = 'customer_service_kb'
    
    # OpenAI配置
    OPENAI_API_KEY: str = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL: str = 'gpt-4o-mini'
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-ada-002'
    
    # JWT配置
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7天
    
    # CORS配置
    ALLOWED_ORIGINS: List[str] = [
        'http://localhost:3000',
        'http://localhost:8000',
        'http://127.0.0.1:3000',
    ]
    
    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: List[str] = [
        'pdf', 'docx', 'doc', 'txt', 'md', 'pptx', 'xlsx', 'csv'
    ]
    UPLOAD_DIR: str = 'uploads'
    
    # RAG配置
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 5
    RERANK_TOP_N: int = 3
    
    # GraphRAG配置
    GRAPH_ENTITY_EXTRACTION_BATCH_SIZE: int = 10
    GRAPH_MAX_HOPS: int = 3
    
    # Celery配置
    CELERY_BROKER_URL: str = os.getenv('CELERY_BROKER_URL', 'redis://localhost:6379/1')
    CELERY_RESULT_BACKEND: str = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/2')
    
    # 日志配置
    LOG_LEVEL: str = 'INFO'
    LOG_FILE: str = 'logs/app.log'
    
    # 分页配置
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    class Config:
        case_sensitive = True
        env_file = '.env'


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


settings = get_settings()