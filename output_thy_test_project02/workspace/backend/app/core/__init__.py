"""
核心配置模块
"""
from app.core.config import settings
from app.core.database import get_db, init_db, cache_service

__all__ = ["settings", "get_db", "init_db", "cache_service"]