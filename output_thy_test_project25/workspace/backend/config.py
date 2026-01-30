from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    
    # 服务器配置
    HOST: str = '0.0.0.0'
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = 'sqlite:///./smart_customer_service.db'
    
    # Redis配置
    REDIS_URL: str = 'redis://localhost:6379/0'
    
    # Neo4j配置
    NEO4J_URI: str = 'bolt://localhost:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'password'
    
    # OpenAI配置
    OPENAI_API_KEY: str = 'your-api-key-here'
    OPENAI_BASE_URL: Optional[str] = None
    OPENAI_MODEL: str = 'gpt-3.5-turbo'
    
    # 向量数据库配置
    CHROMA_PERSIST_DIR: str = './chroma_db'
    
    # 文档存储
    DOCUMENT_STORAGE_PATH: str = './documents'
    
    # RAG配置
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 5
    
    # GraphRAG配置
    GRAPH_EMBEDDING_MODEL: str = 'all-MiniLM-L6-v2'
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:5173']
    
    class Config:
        env_file = '.env'
        case_sensitive = True

settings = Settings()