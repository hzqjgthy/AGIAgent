"""
核心配置文件
包含所有环境变量和系统配置
"""
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """应用配置类"""
    
    # 应用基础配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    API_V1_PREFIX: str = '/api/v1'
    
    # 服务器配置
    HOST: str = '0.0.0.0'
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://postgres:postgres@db:5432/customer_service'
    DATABASE_ECHO: bool = False
    
    # Redis配置
    REDIS_URL: str = 'redis://redis:6379/0'
    
    # JWT认证配置
    SECRET_KEY: str = 'your-secret-key-change-in-production'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # OpenAI API配置
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_API_BASE: Optional[str] = 'https://api.openai.com/v1'
    MODEL_NAME: str = 'gpt-3.5-turbo'
    EMBEDDING_MODEL: str = 'text-embedding-ada-002'
    
    # Neo4j图数据库配置
    NEO4J_URI: str = 'bolt://neo4j:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'password'
    
    # 向量数据库配置
    CHROMA_PERSIST_DIRECTORY: str = './data/chroma'
    
    # RAG配置
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K_RETRIEVAL: int = 5
    
    # GraphRAG配置
    ENTITY_EXTRACTION_THRESHOLD: float = 0.7
    RELATION_EXTRACTION_THRESHOLD: float = 0.6
    MAX_GRAPH_DEPTH: int = 3
    
    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: set = {'.pdf', '.txt', '.doc', '.docx', '.md'}
    
    # Celery配置
    CELERY_BROKER_URL: str = 'redis://redis:6379/1'
    CELERY_RESULT_BACKEND: str = 'redis://redis:6379/2'
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:8000']
    
    # 日志配置
    LOG_LEVEL: str = 'INFO'
    LOG_FILE: str = './logs/app.log'
    
    class Config:
        env_file = '.env'
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


# 全局配置实例
settings = get_settings()