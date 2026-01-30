from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """RAG服务配置"""
    
    # 应用配置
    APP_NAME: str = 'RAG服务'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://admin:admin123@postgres:5432/smart_customer_service'
    
    # ChromaDB配置
    CHROMADB_URL: str = 'http://localhost:8001'
    CHROMADB_COLLECTION: str = 'smart_cs_documents'
    CHROMADB_PERSIST_DIR: str = './chroma_data'
    
    # OpenAI配置
    OPENAI_API_KEY: Optional[str] = os.getenv('OPENAI_API_KEY', '')
    OPENAI_EMBEDDING_MODEL: str = 'text-embedding-ada-002'
    
    # 文档处理配置
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    
    # 检索配置
    DEFAULT_TOP_K: int = 5
    SIMILARITY_THRESHOLD: float = 0.7
    
    # 嵌入模型配置
    EMBEDDING_MODEL_NAME: str = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
    EMBEDDING_DIMENSION: int = 384
    
    class Config:
        env_file = '.env'
        case_sensitive = True


settings = Settings()