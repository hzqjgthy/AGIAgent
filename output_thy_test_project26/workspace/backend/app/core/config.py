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
    
    # OpenAI配置
    OPENAI_API_KEY: str = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL: str = 'gpt-4'
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-ada-002'
    
    # 向量数据库配置
    CHROMA_HOST: str = 'localhost'
    CHROMA_PORT: int = 8001
    CHROMA_PERSIST_DIRECTORY: str = './data/chroma'
    
    # Neo4j图数据库配置
    NEO4J_URI: str = 'bolt://localhost:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'password'
    
    # PostgreSQL配置
    DATABASE_URL: str = 'postgresql://user:password@localhost/dbname'
    
    # Redis配置
    REDIS_HOST: str = 'localhost'
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    
    # JWT配置
    SECRET_KEY: str = 'your-secret-key-here-change-in-production'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:5173']
    
    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_FILE_TYPES: list = ['.pdf', '.txt', '.docx', '.md']
    
    # RAG配置
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    TOP_K_RESULTS: int = 5
    
    # GraphRAG配置
    GRAPH_ENTITY_EXTRACTION: bool = True
    GRAPH_RELATIONSHIP_EXTRACTION: bool = True
    
    class Config:
        env_file = '.env'
        case_sensitive = True

settings = Settings()