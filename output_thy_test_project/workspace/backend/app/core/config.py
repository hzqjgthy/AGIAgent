from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    API_PREFIX: str = '/api/v1'
    
    # 服务器配置
    HOST: str = '0.0.0.0'
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://postgres:postgres@db:5432/intelligent_cs'
    
    # Redis配置
    REDIS_URL: str = 'redis://redis:6379/0'
    
    # 向量数据库配置
    CHROMA_HOST: str = 'chroma'
    CHROMA_PORT: int = 8000
    
    # Neo4j图数据库配置
    NEO4J_URI: str = 'bolt://neo4j:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'neo4j123'
    
    # LLM配置
    OPENAI_API_KEY: str = ''
    OPENAI_API_BASE: str = 'https://api.openai.com/v1'
    OPENAI_MODEL: str = 'gpt-4'
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-ada-002'
    
    # RAG配置
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RETRIEVAL: int = 5
    
    # JWT配置
    SECRET_KEY: str = 'your-secret-key-change-in-production'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7天
    
    # 文件上传配置
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: set = {'.pdf', '.txt', '.md', '.docx'}
    UPLOAD_DIR: str = 'uploads'
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:8000']
    
    class Config:
        env_file = '.env'
        case_sensitive = True


settings = Settings()