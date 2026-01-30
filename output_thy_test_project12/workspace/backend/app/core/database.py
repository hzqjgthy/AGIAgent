from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
from redis import Redis
from neo4j import GraphDatabase
import redis.asyncio as aioredis
from .config import settings

# PostgreSQL数据库配置
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db() -> Generator[Session, None, None]:
    '''
    获取数据库会话
    '''
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Redis客户端
redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)

async def get_async_redis() -> aioredis.Redis:
    '''
    获取异步Redis客户端
    '''
    return await aioredis.from_url(settings.REDIS_URL, decode_responses=True)

# Neo4j驱动
class Neo4jConnection:
    '''
    Neo4j连接管理类
    '''
    def __init__(self):
        self.driver = None
        
    def connect(self):
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        return self
    
    def close(self):
        if self.driver:
            self.driver.close()
    
    def get_session(self):
        if not self.driver:
            self.connect()
        return self.driver.session()

# Neo4j连接实例
neo4j_conn = Neo4jConnection()

def get_neo4j_session():
    '''
    获取Neo4j会话
    '''
    return neo4j_conn.get_session()

def init_db():
    '''
    初始化数据库表
    '''
    Base.metadata.create_all(bind=engine)

def close_db_connections():
    '''
    关闭所有数据库连接
    '''
    redis_client.close()
    neo4j_conn.close()
    engine.dispose()