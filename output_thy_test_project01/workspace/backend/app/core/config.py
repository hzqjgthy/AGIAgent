from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    """应用配置"""
    
    # 应用基础配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    API_PREFIX: str = '/api/v1'
    SECRET_KEY: str = 'your-secret-key-change-in-production'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7天
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://admin:secure_password_123@localhost:5432/customer_service'
    
    # Redis配置
    REDIS_URL: str = 'redis://localhost:6379/0'
    
    # Neo4j图数据库配置
    NEO4J_URI: str = 'bolt://localhost:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'graph_password_123'
    
    # 向量数据库配置
    CHROMA_DB_HOST: str = 'localhost'
    CHROMA_DB_PORT: int = 8001
    
    # OpenAI配置
    OPENAI_API_KEY: str = 'your-api-key-here'
    OPENAI_MODEL: str = 'gpt-4-turbo-preview'
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-3-large'
    
    # 文档存储路径
    UPLOAD_DIR: str = './data/uploads'
    VECTOR_DB_DIR: str = './data/vector_db'
    GRAPH_DB_DIR: str = './data/graph_db'
    LOGS_DIR: str = './data/logs'
    
    # RAG配置
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RETRIEVAL: int = 5
    SIMILARITY_THRESHOLD: float = 0.7
    
    # GraphRAG配置
    GRAPH_ENTITY_EXTRACTION_BATCH_SIZE: int = 10
    GRAPH_MAX_DEPTH: int = 3
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:8080']
    
    # 分页配置
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    class Config:
        env_file = '.env'
        case_sensitive = True

# 创建全局配置实例
settings = Settings()

# 确保必要的目录存在
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.VECTOR_DB_DIR, exist_ok=True)
os.makedirs(settings.GRAPH_DB_DIR, exist_ok=True)
os.makedirs(settings.LOGS_DIR, exist_ok=True)