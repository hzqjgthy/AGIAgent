from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float, Boolean, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from app.core.config import settings

# 创建数据库引擎
engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    '''获取数据库会话'''
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 用户模型
class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    full_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    conversations = relationship('Conversation', back_populates='user')
    feedbacks = relationship('Feedback', back_populates='user')

# 知识文档模型
class Document(Base):
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    file_path = Column(String(500))
    file_type = Column(String(50))
    category = Column(String(100))
    tags = Column(JSON)
    metadata = Column(JSON)
    is_active = Column(Boolean, default=True)
    chunk_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    chunks = relationship('DocumentChunk', back_populates='document')

# 文档分块模型
class DocumentChunk(Base):
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding_id = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    document = relationship('Document', back_populates='chunks')

# 知识图谱实体模型
class GraphEntity(Base):
    __tablename__ = 'graph_entities'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, index=True, nullable=False)
    entity_type = Column(String(100), nullable=False)
    description = Column(Text)
    properties = Column(JSON)
    neo4j_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    relations_as_source = relationship('GraphRelation', foreign_keys='GraphRelation.source_id', back_populates='source_entity')
    relations_as_target = relationship('GraphRelation', foreign_keys='GraphRelation.target_id', back_populates='target_entity')

# 知识图谱关系模型
class GraphRelation(Base):
    __tablename__ = 'graph_relations'
    
    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey('graph_entities.id'), nullable=False)
    target_id = Column(Integer, ForeignKey('graph_entities.id'), nullable=False)
    relation_type = Column(String(100), nullable=False)
    properties = Column(JSON)
    neo4j_id = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    source_entity = relationship('GraphEntity', foreign_keys=[source_id], back_populates='relations_as_source')
    target_entity = relationship('GraphEntity', foreign_keys=[target_id], back_populates='relations_as_target')

# 对话模型
class Conversation(Base):
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(200))
    session_id = Column(String(100), unique=True, index=True)
    status = Column(String(50), default='active')  # active, closed, transferred
    channel = Column(String(50), default='web')  # web, wechat, app
    metadata = Column(JSON)
    started_at = Column(DateTime, default=datetime.utcnow)
    ended_at = Column(DateTime)
    
    # 关系
    user = relationship('User', back_populates='conversations')
    messages = relationship('Message', back_populates='conversation')

# 消息模型
class Message(Base):
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    role = Column(String(50), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    intent = Column(String(100))
    confidence = Column(Float)
    rag_used = Column(Boolean, default=False)
    graphrag_used = Column(Boolean, default=False)
    retrieved_docs = Column(JSON)
    metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    conversation = relationship('Conversation', back_populates='messages')
    feedback = relationship('Feedback', back_populates='message', uselist=False)

# 反馈模型
class Feedback(Base):
    __tablename__ = 'feedbacks'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    message_id = Column(Integer, ForeignKey('messages.id'), nullable=False)
    rating = Column(Integer)  # 1-5 stars
    comment = Column(Text)
    is_helpful = Column(Boolean)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    user = relationship('User', back_populates='feedbacks')
    message = relationship('Message', back_populates='feedback')

# 系统日志模型
class SystemLog(Base):
    __tablename__ = 'system_logs'
    
    id = Column(Integer, primary_key=True, index=True)
    level = Column(String(20), nullable=False)  # INFO, WARNING, ERROR
    module = Column(String(100))
    message = Column(Text, nullable=False)
    details = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

# 创建所有表
def init_db():
    Base.metadata.create_all(bind=engine)