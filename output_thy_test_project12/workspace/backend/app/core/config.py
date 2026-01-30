from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # 应用基础配置
    APP_NAME: str = 'Intelligent Customer Service'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    API_PREFIX: str = '/api'
    
    # 服务器配置
    HOST: str = '0.0.0.0'
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = os.getenv('DATABASE_URL', 'postgresql://admin:admin123@localhost:5432/intelligent_cs')
    
    # Neo4j配置
    NEO4J_URI: str = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    NEO4J_USER: str = os.getenv('NEO4J_USER', 'neo4j')
    NEO4J_PASSWORD: str = os.getenv('NEO4J_PASSWORD', 'password123')
    
    # Redis配置
    REDIS_URL: str = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    
    # JWT配置
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # OpenAI配置
    OPENAI_API_KEY: str = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL: str = 'gpt-4'
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-3-small'
    OPENAI_TEMPERATURE: float = 0.7
    
    # 向量数据库配置
    CHROMA_PERSIST_DIRECTORY: str = './chroma_db'
    FAISS_INDEX_PATH: str = './faiss_index'
    
    # RAG配置
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    TOP_K_RESULTS: int = 5
    
    # GraphRAG配置
    ENTITY_EXTRACTION_BATCH_SIZE: int = 10
    RELATIONSHIP_EXTRACTION_THRESHOLD: float = 0.7
    
    # 文件上传配置
    UPLOAD_DIR: str = './uploads'
    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024  # 100MB
    ALLOWED_EXTENSIONS: set = {'.pdf', '.txt', '.md', '.docx', '.doc', '.pptx', '.xlsx'}
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:8000']
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list = ['*']
    CORS_ALLOW_HEADERS: list = ['*']
    
    # 日志配置
    LOG_LEVEL: str = 'INFO'
    LOG_FILE: str = './logs/app.log'
    
    # Celery配置
    CELERY_BROKER_URL: str = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    CELERY_RESULT_BACKEND: str = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    
    # 分页配置
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    # 会话配置
    SESSION_EXPIRE_MINUTES: int = 30
    MAX_CONVERSATIONS_PER_USER: int = 50
    
    # 缓存配置
    CACHE_TTL: int = 3600  # 1小时
    
    class Config:
        env_file = '.env'
        case_sensitive = True

settings = Settings()