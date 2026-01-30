"""
数据库模型定义
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class User(Base):
    """用户模型"""
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True)
    hashed_password = Column(String(255))
    full_name = Column(String(100))
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    conversations = relationship('Conversation', back_populates='user', cascade='all, delete-orphan')

class Document(Base):
    """文档模型（知识库）"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    file_path = Column(String(500))
    file_type = Column(String(50))
    file_size = Column(Integer)
    metadata = Column(JSON)
    is_active = Column(Boolean, default=True)
    chunk_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    document_chunks = relationship('DocumentChunk', back_populates='document', cascade='all, delete-orphan')

class DocumentChunk(Base):
    """文档分块模型"""
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    vector_id = Column(String(100))  # 向量数据库中的ID
    metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    document = relationship('Document', back_populates='document_chunks')

class Conversation(Base):
    """对话会话模型"""
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    title = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship('User', back_populates='conversations')
    messages = relationship('Message', back_populates='conversation', cascade='all, delete-orphan')

class Message(Base):
    """消息模型"""
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    content = Column(Text, nullable=False)
    metadata = Column(JSON)  # 存储检索到的上下文、使用的模型等信息
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    conversation = relationship('Conversation', back_populates='messages')

class KnowledgeGraphEntity(Base):
    """知识图谱实体模型"""
    __tablename__ = 'kg_entities'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    entity_type = Column(String(100))
    description = Column(Text)
    properties = Column(JSON)
    neo4j_id = Column(Integer)  # Neo4j中的节点ID
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class KnowledgeGraphRelationship(Base):
    """知识图谱关系模型"""
    __tablename__ = 'kg_relationships'
    
    id = Column(Integer, primary_key=True, index=True)
    source_entity_id = Column(Integer, ForeignKey('kg_entities.id'))
    target_entity_id = Column(Integer, ForeignKey('kg_entities.id'))
    relationship_type = Column(String(100), nullable=False)
    properties = Column(JSON)
    neo4j_id = Column(Integer)  # Neo4j中的关系ID
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    source_entity = relationship('KnowledgeGraphEntity', foreign_keys=[source_entity_id])
    target_entity = relationship('KnowledgeGraphEntity', foreign_keys=[target_entity_id])

class SystemLog(Base):
    """系统日志模型"""
    __tablename__ = 'system_logs'
    
    id = Column(Integer, primary_key=True, index=True)
    level = Column(String(20), nullable=False)  # INFO, WARNING, ERROR
    module = Column(String(100))
    message = Column(Text, nullable=False)
    details = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)