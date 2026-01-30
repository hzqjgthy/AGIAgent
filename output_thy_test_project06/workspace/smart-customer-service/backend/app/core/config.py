from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    """应用配置类"""
    
    # 应用基础配置
    APP_NAME: str = 'Smart Customer Service'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    ENVIRONMENT: str = 'development'
    API_PREFIX: str = '/api/v1'
    
    # 安全配置
    SECRET_KEY: str = 'your-secret-key-here-change-in-production'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7天
    
    # 数据库配置
    DATABASE_URL: str = 'postgresql://admin:admin123@localhost:5432/smart_customer_service'
    
    # Redis配置
    REDIS_URL: str = 'redis://localhost:6379/0'
    
    # Neo4j配置
    NEO4J_URI: str = 'bolt://localhost:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'password123'
    
    # Ollama配置
    OLLAMA_BASE_URL: str = 'http://localhost:11434'
    OLLAMA_MODEL: str = 'llama3'
    
    # RabbitMQ配置
    RABBITMQ_URL: str = 'amqp://admin:admin123@localhost:5672/'
    
    # 向量数据库配置
    CHROMA_PERSIST_DIR: str = './vector-db/chroma'
    
    # 知识库配置
    KNOWLEDGE_BASE_DIR: str = './knowledge-base'
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    EMBEDDING_MODEL: str = 'all-MiniLM-L6-v2'
    
    # RAG配置
    RAG_TOP_K: int = 5
    RAG_TEMPERATURE: float = 0.7
    RAG_MAX_TOKENS: int = 2048
    
    # GraphRAG配置
    GRAPHRAG_ENABLED: bool = True
    ENTITY_EXTRACTION_MODEL: str = 'en_core_web_sm'
    
    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024  # 100MB
    ALLOWED_EXTENSIONS: set = {'.pdf', '.docx', '.txt', '.md', '.json'}
    
    # 限流配置
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:8000']
    
    # 日志配置
    LOG_LEVEL: str = 'INFO'
    LOG_FILE: str = './logs/app.log'
    
    class Config:
        env_file = '.env'
        case_sensitive = True

settings = Settings()

# 创建必要的目录
os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
os.makedirs(settings.KNOWLEDGE_BASE_DIR, exist_ok=True)
os.makedirs(os.path.dirname(settings.LOG_FILE), exist_ok=True)