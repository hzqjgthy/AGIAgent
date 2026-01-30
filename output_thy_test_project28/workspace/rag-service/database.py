from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from config import settings

# 创建数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=settings.DEBUG
)

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建基础模型类
Base = declarative_base()


def get_db():
    """数据库依赖注入"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 数据库模型

class DocumentChunk(Base):
    """文档分块表"""
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding_id = Column(String(200))  # ChromaDB中的ID
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        {'sqlite_autoincrement': True}
    )


class EmbeddingCache(Base):
    """嵌入缓存表"""
    __tablename__ = 'embedding_cache'
    
    id = Column(Integer, primary_key=True, index=True)
    text_hash = Column(String(64), unique=True, nullable=False, index=True)
    embedding = Column(JSON, nullable=False)  # 存储嵌入向量
    model_name = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class RetrievalLog(Base):
    """检索日志表"""
    __tablename__ = 'retrieval_logs'
    
    id = Column(Integer, primary_key=True, index=True)
    query = Column(Text, nullable=False)
    query_embedding_id = Column(String(200))
    results_count = Column(Integer, default=0)
    avg_score = Column(Integer)
    search_time_ms = Column(Integer)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow, index=True)