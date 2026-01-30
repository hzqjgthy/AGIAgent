from sqlalchemy import create_engine, Column, Integer, String, DateTime, Float, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from app.core.config import settings
from loguru import logger

Base = declarative_base()

class User(Base):
    '''用户表'''
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default='user')
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Conversation(Base):
    '''对话记录表'''
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), index=True, nullable=False)
    user_id = Column(Integer, index=True)
    message = Column(Text, nullable=False)
    response = Column(Text)
    rag_used = Column(Boolean, default=False)
    graphrag_used = Column(Boolean, default=False)
    confidence = Column(Float)
    intent = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

class Document(Base):
    '''文档记录表'''
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500))
    file_size = Column(Integer)
    file_type = Column(String(50))
    status = Column(String(20), default='indexed')
    chunks_count = Column(Integer, default=0)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

class Feedback(Base):
    '''用户反馈表'''
    __tablename__ = 'feedback'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, index=True)
    rating = Column(Integer)
    comment = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class Analytics(Base):
    '''分析数据表'''
    __tablename__ = 'analytics'
    
    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String(100), index=True)
    metric_value = Column(Float)
    metadata = Column(Text)
    recorded_at = Column(DateTime, default=datetime.utcnow, index=True)

# 创建数据库引擎
engine = None
SessionLocal = None

def init_db():
    '''初始化数据库'''
    global engine, SessionLocal
    
    try:
        # 如果配置了PostgreSQL，使用PostgreSQL
        if hasattr(settings, 'DATABASE_URL') and settings.DATABASE_URL:
            engine = create_engine(settings.DATABASE_URL)
        else:
            # 否则使用SQLite作为默认
            engine = create_engine('sqlite:///./data/customer_service.db', connect_args={'check_same_thread': False})
        
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        
        logger.info('数据库初始化成功')
        
        # 插入示例数据（如果表为空）
        insert_sample_data()
        
    except Exception as e:
        logger.warning(f'数据库初始化警告: {e}，使用SQLite默认配置')
        try:
            engine = create_engine('sqlite:///./data/customer_service.db', connect_args={'check_same_thread': False})
            SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            logger.info('SQLite数据库创建成功')
        except Exception as e2:
            logger.error(f'SQLite创建失败: {e2}')

def insert_sample_data():
    '''插入示例数据'''
    try:
        db = SessionLocal()
        
        # 检查是否已有数据
        if db.query(Analytics).count() == 0:
            sample_analytics = [
                Analytics(metric_name='total_conversations', metric_value=156.0, metadata='{"date": "2025-01-21"}'),
                Analytics(metric_name='active_users', metric_value=45.0),
                Analytics(metric_name='avg_response_time', metric_value=2.3),
                Analytics(metric_name='satisfaction_rate', metric_value=0.89),
                Analytics(metric_name='rag_usage', metric_value=0.75),
                Analytics(metric_name='graphrag_usage', metric_value=0.45),
            ]
            db.add_all(sample_analytics)
            db.commit()
            logger.info('示例数据插入成功')
        
        db.close()
    except Exception as e:
        logger.warning(f'插入示例数据失败: {e}')

def get_db():
    '''获取数据库会话'''
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()