from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from ..core.database import Base

class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    conversations = relationship('Conversation', back_populates='user')
    documents = relationship('Document', back_populates='uploader')

class Conversation(Base):
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(200))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship('User', back_populates='conversations')
    messages = relationship('Message', back_populates='conversation', cascade='all, delete-orphan')

class Message(Base):
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    metadata = Column(JSON)  # 存储额外的元数据，如检索的文档、使用的模型等
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    conversation = relationship('Conversation', back_populates='messages')

class Document(Base):
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    filename = Column(String(255), nullable=False)
    file_type = Column(String(50))
    file_size = Column(Integer)
    content = Column(Text)
    uploader_id = Column(Integer, ForeignKey('users.id'))
    is_processed = Column(Boolean, default=False)
    chunk_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    uploader = relationship('User', back_populates='documents')

class KnowledgeBase(Base):
    __tablename__ = 'knowledge_bases'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    embedding_model = Column(String(100))
    chunk_size = Column(Integer)
    chunk_overlap = Column(Integer)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class GraphEntity(Base):
    __tablename__ = 'graph_entities'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    entity_type = Column(String(50))
    description = Column(Text)
    properties = Column(JSON)
    document_id = Column(Integer, ForeignKey('documents.id'))
    created_at = Column(DateTime, default=datetime.utcnow)

class GraphRelation(Base):
    __tablename__ = 'graph_relations'
    
    id = Column(Integer, primary_key=True, index=True)
    source_entity_id = Column(Integer, ForeignKey('graph_entities.id'))
    target_entity_id = Column(Integer, ForeignKey('graph_entities.id'))
    relation_type = Column(String(50))
    properties = Column(JSON)
    document_id = Column(Integer, ForeignKey('documents.id'))
    created_at = Column(DateTime, default=datetime.utcnow)