from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://postgres:postgres@localhost:5432/customer_service'
    REDIS_URL: str = 'redis://localhost:6379/0'
    
    # Neo4j配置
    NEO4J_URI: str = 'bolt://localhost:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'neo4j'
    
    # OpenAI配置
    OPENAI_API_KEY: str = ''
    OPENAI_MODEL: str = 'gpt-4'
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-3-small'
    
    # JWT配置
    SECRET_KEY: str = 'your-secret-key-here'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # 文件上传配置
    UPLOAD_DIR: str = './uploads'
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: set = {'.pdf', '.docx', '.txt', '.md'}
    
    # RAG配置
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 5
    
    # GraphRAG配置
    GRAPH_ENABLED: bool = True
    ENTITY_EXTRACTION_BATCH_SIZE: int = 10
    
    # Celery配置
    CELERY_BROKER_URL: str = 'redis://localhost:6379/1'
    CELERY_RESULT_BACKEND: str = 'redis://localhost:6379/2'
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:8000']
    
    class Config:
        env_file = '.env'
        case_sensitive = True


settings = Settings()