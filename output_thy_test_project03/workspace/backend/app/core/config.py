"""
核心配置文件
"""
from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    """应用配置"""
    
    # 应用基础配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    
    # API配置
    API_V1_PREFIX: str = '/api/v1'
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://postgres:postgres@db:5432/customer_service'
    POSTGRES_USER: str = 'postgres'
    POSTGRES_PASSWORD: str = 'postgres'
    POSTGRES_DB: str = 'customer_service'
    
    # 向量数据库配置
    CHROMA_HOST: str = 'localhost'
    CHROMA_PORT: int = 8001
    CHROMA_PERSIST_DIRECTORY: str = './data/chroma_db'
    
    # Neo4j图数据库配置（GraphRAG）
    NEO4J_URI: str = 'bolt://neo4j:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'password'
    
    # LLM配置
    OPENAI_API_KEY: Optional[str] = os.getenv('OPENAI_API_KEY', '')
    OPENAI_API_BASE: Optional[str] = os.getenv('OPENAI_API_BASE', 'https://api.openai.com/v1')
    LLM_MODEL: str = 'gpt-3.5-turbo'
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 2000
    
    # LangChain配置
    LANGCHAIN_API_KEY: Optional[str] = os.getenv('LANGCHAIN_API_KEY', '')
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_PROJECT: str = 'customer-service'
    
    # RAG配置
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    TOP_K_RESULTS: int = 5
    
    # GraphRAG配置
    GRAPH_ENTITY_EXTRACTION_THRESHOLD: float = 0.5
    GRAPH_RELATIONSHIP_EXTRACTION_THRESHOLD: float = 0.5
    
    # 文档存储配置
    DOCUMENTS_STORAGE_PATH: str = './data/documents'
    UPLOAD_FOLDER: str = './data/uploads'
    
    # WebSocket配置
    WS_MESSAGE_QUEUE_SIZE: int = 100
    
    # 日志配置
    LOG_LEVEL: str = 'INFO'
    LOG_FILE: str = './logs/app.log'
    
    # JWT配置
    SECRET_KEY: str = 'your-secret-key-here-change-in-production'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # 限流配置
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_PERIOD: int = 60
    
    class Config:
        env_file = '.env'
        case_sensitive = True

# 创建全局配置实例
settings = Settings()