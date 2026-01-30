from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # 应用基础配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    API_PREFIX: str = '/api/v1'
    
    # 服务器配置
    HOST: str = '0.0.0.0'
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://postgres:postgres@db:5432/customer_service'
    
    # Redis配置
    REDIS_URL: str = 'redis://redis:6379/0'
    
    # Neo4j图数据库配置
    NEO4J_URI: str = 'bolt://neo4j:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'neo4j123'
    
    # OpenAI配置
    OPENAI_API_KEY: str = 'your-openai-api-key'
    OPENAI_MODEL: str = 'gpt-4-turbo-preview'
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-3-large'
    
    # ChromaDB配置
    CHROMA_PERSIST_DIR: str = './data/chroma'
    
    # Elasticsearch配置
    ELASTICSEARCH_URL: str = 'http://elasticsearch:9200'
    ELASTICSEARCH_INDEX: str = 'customer_service'
    
    # JWT配置
    SECRET_KEY: str = 'your-secret-key-change-in-production'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:5173']
    
    # 文件上传配置
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_FILE_TYPES: list = ['.pdf', '.txt', '.doc', '.docx', '.md']
    
    # RAG配置
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 5
    
    # GraphRAG配置
    GRAPH_ENTITY_EXTRACTION_BATCH_SIZE: int = 10
    GRAPH_MAX_DEPTH: int = 3
    
    # Celery配置
    CELERY_BROKER_URL: str = 'redis://redis:6379/1'
    CELERY_RESULT_BACKEND: str = 'redis://redis:6379/2'
    
    # 日志配置
    LOG_LEVEL: str = 'INFO'
    LOG_FILE: str = './logs/app.log'
    
    class Config:
        env_file = '.env'
        case_sensitive = True

settings = Settings()