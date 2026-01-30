"""
数据库连接配置
"""
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
import redis
from neo4j import GraphDatabase
from .config import settings

# PostgreSQL数据库配置
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    获取数据库会话
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Redis连接配置
class RedisClient:
    """Redis客户端"""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                max_connections=50
            )
        return cls._instance
    
    @property
    def client(self):
        return self._client._client
    
    def get(self, key: str):
        """获取缓存"""
        return self.client.get(key)
    
    def set(self, key: str, value: str, ex: int = None):
        """设置缓存"""
        return self.client.set(key, value, ex=ex)
    
    def delete(self, key: str):
        """删除缓存"""
        return self.client.delete(key)
    
    def exists(self, key: str) -> bool:
        """检查键是否存在"""
        return self.client.exists(key) > 0


redis_client = RedisClient()


# Neo4j图数据库配置
class Neo4jClient:
    """Neo4j客户端"""
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
        return cls._instance
    
    @property
    def driver(self):
        return self._driver._driver
    
    def close(self):
        """关闭连接"""
        self._driver._driver.close()
    
    def execute_query(self, query: str, parameters: dict = None):
        """执行Cypher查询"""
        with self._driver._driver.session() as session:
            result = session.run(query, parameters or {})
            return [record for record in result]
    
    def execute_write(self, query: str, parameters: dict = None):
        """执行写入操作"""
        with self._driver._driver.session() as session:
            result = session.run(query, parameters or {})
            return result.consume()


neo4j_client = Neo4jClient()