'''
配置管理模块
'''
from pydantic_settings import BaseSettings
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    '''应用配置'''
    
    # 应用基础配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    
    # OpenAI配置
    OPENAI_API_KEY: str = os.getenv('OPENAI_API_KEY', '')
    OPENAI_API_BASE: str = os.getenv('OPENAI_API_BASE', 'https://api.openai.com/v1')
    OPENAI_MODEL: str = os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo')
    OPENAI_EMBEDDING_MODEL: str = os.getenv('OPENAI_EMBEDDING_MODEL', 'text-embedding-ada-002')
    
    # 数据库配置
    DATABASE_URL: str = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/intelligent_cs')
    
    # Redis配置
    REDIS_URL: str = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    
    # Neo4j配置
    NEO4J_URI: str = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    NEO4J_USER: str = os.getenv('NEO4J_USER', 'neo4j')
    NEO4J_PASSWORD: str = os.getenv('NEO4J_PASSWORD', 'neo4j123')
    
    # Chroma配置
    CHROMA_HOST: str = os.getenv('CHROMA_HOST', 'localhost')
    CHROMA_PORT: int = int(os.getenv('CHROMA_PORT', '8001'))
    
    # JWT配置
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'your-secret-key-change-this')
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # RAG配置
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K_RETRIEVAL: int = 5
    TEMPERATURE: float = 0.7
    MAX_TOKENS: int = 2000
    
    # 文件上传配置
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_FILE_TYPES: list = ['.pdf', '.txt', '.docx', '.md', '.json']
    UPLOAD_DIR: str = './uploads'
    
    # 分页配置
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    class Config:
        case_sensitive = True
        env_file = '.env'

# 创建全局配置实例
settings = Settings()