from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """应用配置"""
    
    # 应用基础配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://admin:admin123@localhost:5432/smart_customer_service'
    
    # Neo4j图数据库配置
    NEO4J_URI: str = 'bolt://localhost:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'password123'
    
    # Redis配置
    REDIS_URL: str = 'redis://localhost:6379'
    
    # ChromaDB向量数据库配置
    CHROMADB_URL: str = 'http://localhost:8001'
    CHROMADB_COLLECTION: str = 'smart_cs_documents'
    
    # OpenAI配置
    OPENAI_API_KEY: Optional[str] = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL: str = 'gpt-3.5-turbo'
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-ada-002'
    
    # JWT认证配置
    SECRET_KEY: str = 'your-secret-key-here-change-in-production'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # RAG配置
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 5
    
    # 文件上传配置
    UPLOAD_DIR: str = './uploads'
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: set = {'.txt', '.pdf', '.doc', '.docx', '.md'}
    
    # 聊天配置
    MAX_CONTEXT_LENGTH: int = 10
    DEFAULT_TEMPERATURE: float = 0.7
    
    # 服务端口
    BACKEND_PORT: int = 8000
    RAG_SERVICE_PORT: int = 8002
    GRAPH_RAG_SERVICE_PORT: int = 8003
    
    class Config:
        env_file = '.env'
        case_sensitive = True


settings = Settings()