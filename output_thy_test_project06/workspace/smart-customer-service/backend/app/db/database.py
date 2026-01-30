from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
from app.core.config import settings
import redis
from neo4j import GraphDatabase
import logging

logger = logging.getLogger(__name__)

# PostgreSQL数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    echo=settings.DEBUG
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 声明基类
Base = declarative_base()

def get_db() -> Generator[Session, None, None]:
    """获取数据库会话的依赖注入函数"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """初始化数据库表"""
    from app.models import User, Conversation, Message, Document, DocumentChunk, KnowledgeEntity, KnowledgeRelation
    Base.metadata.create_all(bind=engine)
    logger.info('Database tables created successfully')

# Redis连接管理
class RedisClient:
    """Redis客户端单例"""
    _instance = None
    _client = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._client is None:
            self._client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                max_connections=20
            )
            logger.info('Redis client initialized')
    
    def get_client(self):
        return self._client

def get_redis() -> redis.Redis:
    """获取Redis客户端的依赖注入函数"""
    redis_client = RedisClient()
    return redis_client.get_client()

# Neo4j连接管理
class Neo4jClient:
    """Neo4j客户端单例"""
    _instance = None
    _driver = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._driver is None:
            self._driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            logger.info('Neo4j driver initialized')
    
    def get_driver(self):
        return self._driver
    
    def close(self):
        if self._driver:
            self._driver.close()

def get_neo4j():
    """获取Neo4j驱动的依赖注入函数"""
    neo4j_client = Neo4jClient()
    return neo4j_client.get_driver()

def init_neo4j():
    """初始化Neo4j数据库约束和索引"""
    driver = get_neo4j()
    with driver.session() as session:
        # 创建实体节点的唯一性约束
        session.run('CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE')
        
        # 创建全文索引
        session.run('CREATE INDEX entity_name_fulltext IF NOT EXISTS FOR (e:Entity) ON EACH [e.name, e.description]')
        
        logger.info('Neo4j constraints and indexes created successfully')

def test_connections():
    """测试所有数据库连接"""
    try:
        # 测试PostgreSQL
        db = SessionLocal()
        db.execute('SELECT 1')
        db.close()
        logger.info('✅ PostgreSQL connection successful')
        
        # 测试Redis
        redis_client = get_redis()
        redis_client.ping()
        logger.info('✅ Redis connection successful')
        
        # 测试Neo4j
        neo4j_driver = get_neo4j()
        with neo4j_driver.session() as session:
            session.run('RETURN 1')
        logger.info('✅ Neo4j connection successful')
        
        return True
    except Exception as e:
        logger.error(f'❌ Database connection failed: {str(e)}')
        return False