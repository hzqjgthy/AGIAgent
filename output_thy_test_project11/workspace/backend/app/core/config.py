from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # 应用配置
    APP_NAME: str = '智能客服系统'
    APP_VERSION: str = '1.0.0'
    DEBUG: bool = True
    
    # API配置
    API_V1_PREFIX: str = '/api/v1'
    
    # 数据库配置
    POSTGRES_HOST: str = 'localhost'
    POSTGRES_PORT: int = 5432
    POSTGRES_USER: str = 'postgres'
    POSTGRES_PASSWORD: str = 'postgres'
    POSTGRES_DB: str = 'customer_service'
    
    # Redis配置
    REDIS_HOST: str = 'localhost'
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    
    # JWT配置
    SECRET_KEY: str = 'your-secret-key-here-change-in-production'
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7天
    
    # OpenAI配置
    OPENAI_API_KEY: str = ''
    OPENAI_MODEL: str = 'gpt-3.5-turbo'
    
    # 向量数据库配置
    CHROMA_PERSIST_DIR: str = './chroma_db'
    
    # Neo4j配置
    NEO4J_URI: str = 'bolt://localhost:7687'
    NEO4J_USER: str = 'neo4j'
    NEO4J_PASSWORD: str = 'password'
    
    # 文件上传配置
    UPLOAD_DIR: str = './uploads'
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    
    # CORS配置
    CORS_ORIGINS: list = ['http://localhost:3000', 'http://localhost:5173']
    
    @property
    def DATABASE_URL(self) -> str:
        return f'postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}'
    
    @property
    def REDIS_URL(self) -> str:
        return f'redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}'
    
    class Config:
        env_file = '.env'
        case_sensitive = True

settings = Settings()