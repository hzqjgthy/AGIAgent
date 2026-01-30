from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base

class KnowledgeBase(Base):
    __tablename__ = 'knowledge_bases'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # 配置
    is_active = Column(Boolean, default=True)
    is_public = Column(Boolean, default=False)
    chunk_size = Column(Integer, default=1000)
    chunk_overlap = Column(Integer, default=200)
    
    # 向量化配置
    embedding_model = Column(String(50), default='text-embedding-3-small')
    vector_store_type = Column(String(20), default='chroma')  # chroma, faiss
    
    # GraphRAG配置
    enable_graph = Column(Boolean, default=True)
    entity_types = Column(JSON)  # 存储实体类型配置
    
    # 统计信息
    document_count = Column(Integer, default=0)
    total_chunks = Column(Integer, default=0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    owner = relationship('User', back_populates='knowledge_bases')
    documents = relationship('Document', back_populates='knowledge_base', cascade='all, delete-orphan')

class Document(Base):
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    knowledge_base_id = Column(Integer, ForeignKey('knowledge_bases.id'), nullable=False)
    uploader_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    
    # 文档信息
    title = Column(String(200), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)
    file_type = Column(String(50))
    
    # 处理状态
    status = Column(String(20), default='pending')  # pending, processing, completed, failed
    processing_status = Column(JSON)  # 存储处理进度信息
    
    # 元数据
    page_count = Column(Integer)
    chunk_count = Column(Integer, default=0)
    word_count = Column(Integer)
    
    # 向量化信息
    vectorized = Column(Boolean, default=False)
    vector_store_path = Column(String(500))
    
    # GraphRAG信息
    entities_extracted = Column(Integer, default=0)
    relationships_extracted = Column(Integer, default=0)
    
    # 错误信息
    error_message = Column(Text)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    knowledge_base = relationship('KnowledgeBase', back_populates='documents')
    uploader = relationship('User', back_populates='documents')
    chunks = relationship('DocumentChunk', back_populates='document', cascade='all, delete-orphan')

class DocumentChunk(Base):
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    
    # 内容
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    
    # 元数据
    page_number = Column(Integer)
    start_char = Column(Integer)
    end_char = Column(Integer)
    
    # 向量
    embedding_id = Column(String(100))  # 向量数据库中的ID
    
    # GraphRAG
    entities = Column(JSON)  # 提取的实体
    relationships = Column(JSON)  # 提取的关系
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    document = relationship('Document', back_populates='chunks')

class Feedback(Base):
    __tablename__ = 'feedbacks'
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    message_id = Column(Integer, ForeignKey('messages.id'))
    
    # 反馈内容
    rating = Column(Integer, nullable=False)  # 1-5星
    comment = Column(Text)
    category = Column(String(50))  # accuracy, helpfulness, clarity, etc.
    
    # 系统使用
    is_used_for_training = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    user = relationship('User', back_populates='feedbacks')