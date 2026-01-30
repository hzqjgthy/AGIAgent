from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseModel):
    """GraphRAG服务配置"""
    
    # 应用配置
    APP_NAME: str = 'GraphRAG服务'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://admin:admin123@postgres:5432/smart_customer_service'
    
    # Neo4j配置
    NEO4J_URI: str = 'bolt://localhost:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'password123'
    
    # OpenAI配置
    OPENAI_API_KEY: Optional[str] = os.getenv('OPENAI_API_KEY', '')
    OPENAI_MODEL: str = 'gpt-3.5-turbo'
    
    # NLP配置
    ENTITY_EXTRACTION_MODEL: str = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
    SIMILARITY_THRESHOLD: float = 0.7
    
    # 图遍历配置
    DEFAULT_MAX_DEPTH: int = 2
    DEFAULT_LIMIT: int = 10
    
    class Config:
        env_file = '.env'
        case_sensitive = True


settings = Settings()