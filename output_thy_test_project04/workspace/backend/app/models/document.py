"""
文档和知识库模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base


class Document(Base):
    """文档表"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)
    mime_type = Column(String(100))
    content = Column(Text)  # 原始文本内容
    uploader_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    status = Column(String(20), default='processing')  # processing, indexed, failed
    
    # 向量化信息
    is_vectorized = Column(Boolean, default=False)
    chunk_count = Column(Integer, default=0)
    
    # GraphRAG信息
    is_graph_processed = Column(Boolean, default=False)
    entity_count = Column(Integer, default=0)
    relation_count = Column(Integer, default=0)
    
    # 元数据
    metadata = Column(JSON)  # 存储文档的额外信息
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    uploader = relationship('User', back_populates='documents')
    chunks = relationship('DocumentChunk', back_populates='document', cascade='all, delete-orphan')


class DocumentChunk(Base):
    """文档分块表 - 用于向量检索"""
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    
    # 向量信息
    embedding_id = Column(String(100))  # 向量数据库中的ID
    
    # 元数据
    page_number = Column(Integer)
    metadata = Column(JSON)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    document = relationship('Document', back_populates='chunks')


class KnowledgeEntity(Base):
    """知识实体表 - 用于GraphRAG"""
    __tablename__ = 'knowledge_entities'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    entity_type = Column(String(100), nullable=False)  # person, organization, concept, etc.
    description = Column(Text)
    
    # Neo4j图数据库同步
    neo4j_id = Column(Integer)
    is_synced = Column(Boolean, default=False)
    
    # 统计信息
    mention_count = Column(Integer, default=0)
    confidence_score = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class KnowledgeRelation(Base):
    """知识关系表 - 用于GraphRAG"""
    __tablename__ = 'knowledge_relations'
    
    id = Column(Integer, primary_key=True, index=True)
    source_entity_id = Column(Integer, ForeignKey('knowledge_entities.id'), nullable=False)
    target_entity_id = Column(Integer, ForeignKey('knowledge_entities.id'), nullable=False)
    relation_type = Column(String(100), nullable=False)  # contains, related_to, etc.
    description = Column(Text)
    
    # Neo4j图数据库同步
    neo4j_id = Column(Integer)
    is_synced = Column(Boolean, default=False)
    
    # 来源文档
    source_document_id = Column(Integer, ForeignKey('documents.id'))
    
    # 置信度
    confidence_score = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())