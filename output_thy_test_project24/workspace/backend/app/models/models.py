from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Float, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db.database import Base


class User(Base):
    """用户模型"""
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
    knowledge_bases = relationship('KnowledgeBase', back_populates='owner')


class Conversation(Base):
    """对话模型"""
    __tablename__ = 'conversations'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(200), default='新对话')
    status = Column(String(20), default='active')  # active, archived, deleted
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship('User', back_populates='conversations')
    messages = relationship('Message', back_populates='conversation', order_by='Message.created_at')


class Message(Base):
    """消息模型"""
    __tablename__ = 'messages'
    
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey('conversations.id'), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    metadata = Column(JSON)  # 存储额外的元数据，如使用的检索方法、相似度分数等
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    conversation = relationship('Conversation', back_populates='messages')


class KnowledgeBase(Base):
    """知识库模型"""
    __tablename__ = 'knowledge_bases'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    owner = relationship('User', back_populates='knowledge_bases')
    documents = relationship('Document', back_populates='knowledge_base')


class Document(Base):
    """文档模型"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    knowledge_base_id = Column(Integer, ForeignKey('knowledge_bases.id'), nullable=False)
    title = Column(String(200), nullable=False)
    file_path = Column(String(500))
    file_type = Column(String(20))
    file_size = Column(Integer)
    content = Column(Text)
    chunk_count = Column(Integer, default=0)
    status = Column(String(20), default='processing')  # processing, completed, failed
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    knowledge_base = relationship('KnowledgeBase', back_populates='documents')
    chunks = relationship('DocumentChunk', back_populates='document')


class DocumentChunk(Base):
    """文档分块模型"""
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding = Column(JSON)  # 向量嵌入
    metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    document = relationship('Document', back_populates='chunks')


class GraphEntity(Base):
    """图实体模型"""
    __tablename__ = 'graph_entities'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False)
    description = Column(Text)
    properties = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class GraphRelation(Base):
    """图关系模型"""
    __tablename__ = 'graph_relations'
    
    id = Column(Integer, primary_key=True, index=True)
    source_entity_id = Column(Integer, ForeignKey('graph_entities.id'), nullable=False)
    target_entity_id = Column(Integer, ForeignKey('graph_entities.id'), nullable=False)
    relation_type = Column(String(50), nullable=False)
    properties = Column(JSON)
    weight = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    source_entity = relationship('GraphEntity', foreign_keys=[source_entity_id])
    target_entity = relationship('GraphEntity', foreign_keys=[target_entity_id])


class QueryLog(Base):
    """查询日志模型"""
    __tablename__ = 'query_logs'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'))
    conversation_id = Column(Integer, ForeignKey('conversations.id'))
    query = Column(Text, nullable=False)
    response = Column(Text)
    retrieval_method = Column(String(50))  # rag, graphrag, hybrid
    retrieved_docs = Column(JSON)
    latency_ms = Column(Integer)
    satisfaction_score = Column(Integer)  # 1-5分
    created_at = Column(DateTime, default=datetime.utcnow)


class SystemConfig(Base):
    """系统配置模型"""
    __tablename__ = 'system_configs'
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(JSON)
    description = Column(Text)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)