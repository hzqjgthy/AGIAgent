"""
数据库连接和会话管理
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
from redis import Redis
from .config import settings
import redis.exceptions

# PostgreSQL数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG
)

# 会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 导入Base用于创建表
from app.models.database import Base


def get_db() -> Generator[Session, None, None]:
    """
    获取数据库会话的依赖注入函数
    用于FastAPI的依赖注入
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """初始化数据库，创建所有表"""
    from app.models.database import Base
    Base.metadata.create_all(bind=engine)


# Redis连接
redis_client: Redis = Redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True,
    max_connections=50
)


def get_redis() -> Redis:
    """
    获取Redis客户端
    """
    try:
        # 测试连接
        redis_client.ping()
        return redis_client
    except redis.exceptions.ConnectionError:
        # 如果连接失败，尝试重新连接
        global redis_client
        redis_client = Redis.from_url(settings.REDIS_URL)
        return redis_client


class CacheService:
    """缓存服务封装"""
    
    def __init__(self, redis_client: Redis):
        self.redis = redis_client
    
    async def get(self, key: str) -> str | None:
        """获取缓存"""
        try:
            return self.redis.get(key)
        except Exception:
            return None
    
    async def set(self, key: str, value: str, expire: int = 3600):
        """设置缓存"""
        try:
            self.redis.setex(key, expire, value)
        except Exception:
            pass
    
    async def delete(self, key: str):
        """删除缓存"""
        try:
            self.redis.delete(key)
        except Exception:
            pass
    
    async def exists(self, key: str) -> bool:
        """检查缓存是否存在"""
        try:
            return bool(self.redis.exists(key))
        except Exception:
            return False


# 创建全局缓存服务实例
cache_service = CacheService(redis_client)