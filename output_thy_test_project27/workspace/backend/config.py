"""
配置管理模块
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""
    
    # 应用基本配置
    APP_NAME: str = "智能客服系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # API配置
    API_PREFIX: str = "/api/v1"
    
    # CORS配置
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:8000"]
    
    # OpenAI配置
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-3.5-turbo"
    
    # 向量数据库配置
    CHROMA_PERSIST_DIR: str = "./data/chroma"
    
    # 图数据库配置
    GRAPH_PERSIST_DIR: str = "./data/graph"
    
    # 知识库配置
    KNOWLEDGE_BASE_DIR: str = "./knowledge_base"
    
    # 文件上传配置
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: list = [".pdf", ".txt", ".md", ".docx"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()