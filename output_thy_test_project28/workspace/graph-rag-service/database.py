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

class GraphEntity(Base):
    """知识图谱实体表"""
    __tablename__ = 'graph_entities'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    type = Column(String(100), nullable=False)
    description = Column(Text)
    properties = Column(JSON, default={})
    source_document_id = Column(Integer, ForeignKey('knowledge_documents.id'))
    confidence = Column(Integer, default=1.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class GraphRelationship(Base):
    """知识图谱关系表"""
    __tablename__ = 'graph_relationships'
    
    id = Column(Integer, primary_key=True, index=True)
    source_entity_id = Column(Integer, nullable=False)
    target_entity_id = Column(Integer, nullable=False)
    relationship_type = Column(String(100), nullable=False)
    properties = Column(JSON, default={})
    confidence = Column(Integer, default=1.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        {'sqlite_autoincrement': True}
    )


class GraphQueryLog(Base):
    """图查询日志表"""
    __tablename__ = 'graph_query_logs'
    
    id = Column(Integer, primary_key=True, index=True)
    query = Column(Text, nullable=False)
    extracted_entities = Column(JSON, default=[])
    nodes_found = Column(Integer, default=0)
    relationships_found = Column(Integer, default=0)
    search_time_ms = Column(Integer)
    metadata = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class EntityExtractionCache(Base):
    """实体提取缓存表"""
    __tablename__ = 'entity_extraction_cache'
    
    id = Column(Integer, primary_key=True, index=True)
    text_hash = Column(String(64), unique=True, nullable=False, index=True)
    entities = Column(JSON, nullable=False)
    model_name = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)