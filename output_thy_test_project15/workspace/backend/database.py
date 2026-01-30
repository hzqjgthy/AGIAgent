'''
数据库配置和会话管理
'''
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import NullPool
import os
from dotenv import load_dotenv
from loguru import logger

# 加载环境变量
load_dotenv()

# 数据库URL
DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/intelligent_cs')

# 创建数据库引擎
engine = create_engine(
    DATABASE_URL,
    poolclass=NullPool,
    echo=False,
    pool_pre_ping=True
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基础模型类
Base = declarative_base()

# 数据库依赖
def get_db() -> Session:
    '''获取数据库会话'''
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 初始化数据库
def init_db():
    '''初始化数据库表'''
    from models import User, Conversation, Message, KnowledgeBase, Document
    Base.metadata.create_all(bind=engine)
    logger.info('数据库表创建成功')

# 清理数据库
def drop_db():
    '''清理数据库表'''
    Base.metadata.drop_all(bind=engine)
    logger.info('数据库表已删除')