from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # API配置
    API_V1_STR: str = '/api/v1'
    PROJECT_NAME: str = '智能客服系统'
    VERSION: str = '1.0.0'
    
    # 服务器配置
    HOST: str = '0.0.0.0'
    PORT: int = 8000
    
    # 数据库配置
    POSTGRES_SERVER: str = os.getenv('POSTGRES_SERVER', 'localhost')
    POSTGRES_USER: str = os.getenv('POSTGRES_USER', 'postgres')
    POSTGRES_PASSWORD: str = os.getenv('POSTGRES_PASSWORD', 'postgres')
    POSTGRES_DB: str = os.getenv('POSTGRES_DB', 'customer_service')
    POSTGRES_PORT: int = int(os.getenv('POSTGRES_PORT', '5432'))
    
    # Neo4j配置
    NEO4J_URI: str = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    NEO4J_USER: str = os.getenv('NEO4J_USER', 'neo4j')
    NEO4J_PASSWORD: str = os.getenv('NEO4J_PASSWORD', 'neo4j123')
    
    # Qdrant配置
    QDRANT_HOST: str = os.getenv('QDRANT_HOST', 'localhost')
    QDRANT_PORT: int = int(os.getenv('QDRANT_PORT', '6333'))
    QDRANT_COLLECTION: str = os.getenv('QDRANT_COLLECTION', 'customer_service')
    
    # OpenAI配置
    OPENAI_API_KEY: str = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL: str = os.getenv('OPENAI_MODEL', 'gpt-4')
    OPENAI_EMBEDDING_MODEL: str = os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-3-large')
    
    # JWT配置
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7天
    
    # 文件存储
    UPLOAD_DIR: str = 'data/uploads'
    KNOWLEDGE_BASE_DIR: str = 'data/knowledge_base'
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    
    # RAG配置
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 5
    TEMPERATURE: float = 0.7
    
    # CORS配置
    BACKEND_CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:8000']
    
    # 日志配置
    LOG_LEVEL: str = 'INFO'
    LOG_FILE: str = 'logs/app.log'
    
    class Config:
        case_sensitive = True
        env_file = '.env'

settings = Settings()

# 数据库URL
DATABASE_URL = f'postgresql://{settings.POSTGRES_USER}:{settings.POSTGRES_PASSWORD}@{settings.POSTGRES_SERVER}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}'