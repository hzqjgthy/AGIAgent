from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional

class Settings(BaseSettings):
    """应用配置"""
    
    # 应用基础配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    ENVIRONMENT: str = 'development'
    
    # API配置
    API_V1_PREFIX: str = '/api/v1'
    PROJECT_NAME: str = 'Customer Service System'
    
    # 数据库配置
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    
    # Redis配置
    REDIS_URL: str
    
    # Neo4j图数据库配置
    NEO4J_URI: str
    NEO4J_USER: str
    NEO4J_PASSWORD: str
    
    # Qdrant向量数据库配置
    QDRANT_URL: str
    QDRANT_API_KEY: Optional[str] = None
    QDRANT_COLLECTION_NAME: str = 'customer_service_kb'
    
    # MinIO配置
    MINIO_ENDPOINT: str
    MINIO_ACCESS_KEY: str
    MINIO_SECRET_KEY: str
    MINIO_BUCKET_NAME: str = 'customer-service'
    MINIO_SECURE: bool = False
    
    # JWT配置
    JWT_SECRET: str
    JWT_ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # OpenAI配置
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = 'gpt-4'
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-3-large'
    
    # 服务端口配置
    BACKEND_PORT: int = 8000
    RAG_SERVICE_PORT: int = 8001
    GRAPHRAG_SERVICE_PORT: int = 8002
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:8000']
    
    # 限流配置
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_FILE_TYPES: list = ['.pdf', '.docx', '.txt', '.md', '.csv', '.xlsx']
    
    # 缓存配置
    CACHE_TTL: int = 3600  # 1小时
    
    # 日志配置
    LOG_LEVEL: str = 'INFO'
    LOG_FILE: str = 'logs/app.log'
    
    class Config:
        case_sensitive = True
        env_file = '.env'

@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()

# 全局配置实例
settings = get_settings()