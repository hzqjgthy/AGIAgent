from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
from app.core.config import settings
from typing import AsyncGenerator
import redis.asyncio as redis
from neo4j import AsyncGraphDatabase
from qdrant_client import QdrantClient
from qdrant_client.async_client import AsyncQdrantClient
from loguru import logger

# SQLAlchemy Base
Base = declarative_base()

# PostgreSQL异步引擎
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=settings.DATABASE_POOL_SIZE,
    max_overflow=settings.DATABASE_MAX_OVERFLOW,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_recycle=3600,
)

# 异步会话工厂
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """获取数据库会话"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            logger.error(f'数据库会话错误: {e}')
            await session.rollback()
            raise
        finally:
            await session.close()

# Redis连接管理
class RedisManager:
    def __init__(self):
        self.redis = None
    
    async def connect(self):
        """连接Redis"""
        self.redis = await redis.from_url(
            settings.REDIS_URL,
            encoding='utf-8',
            decode_responses=True,
            max_connections=50
        )
        logger.info('Redis连接成功')
    
    async def disconnect(self):
        """断开Redis连接"""
        if self.redis:
            await self.redis.close()
            logger.info('Redis连接已关闭')
    
    async def get(self, key: str) -> str:
        """获取缓存"""
        return await self.redis.get(key)
    
    async def set(self, key: str, value: str, ex: int = None) -> bool:
        """设置缓存"""
        return await self.redis.set(key, value, ex=ex)
    
    async def delete(self, key: str) -> int:
        """删除缓存"""
        return await self.redis.delete(key)
    
    async def exists(self, key: str) -> int:
        """检查键是否存在"""
        return await self.redis.exists(key)

# Neo4j连接管理
class Neo4jManager:
    def __init__(self):
        self.driver = None
    
    async def connect(self):
        """连接Neo4j"""
        self.driver = AsyncGraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        logger.info('Neo4j连接成功')
    
    async def disconnect(self):
        """断开Neo4j连接"""
        if self.driver:
            await self.driver.close()
            logger.info('Neo4j连接已关闭')
    
    async def execute_query(self, query: str, parameters: dict = None):
        """执行Cypher查询"""
        async with self.driver.session() as session:
            result = await session.run(query, parameters or {})
            return await result.data()

# Qdrant客户端管理
class QdrantManager:
    def __init__(self):
        self.client: AsyncQdrantClient = None
    
    async def connect(self):
        """连接Qdrant"""
        self.client = AsyncQdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY
        )
        logger.info('Qdrant连接成功')
    
    async def disconnect(self):
        """断开Qdrant连接"""
        if self.client:
            await self.client.close()
            logger.info('Qdrant连接已关闭')

# 全局连接管理器实例
redis_manager = RedisManager()
neo4j_manager = Neo4jManager()
qdrant_manager = QdrantManager()

async def init_connections():
    """初始化所有数据库连接"""
    await redis_manager.connect()
    await neo4j_manager.connect()
    await qdrant_manager.connect()

async def close_connections():
    """关闭所有数据库连接"""
    await redis_manager.disconnect()
    await neo4j_manager.disconnect()
    await qdrant_manager.disconnect()