"""
文档和知识库数据模型
"""
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from ..core.database import Base
import enum


class DocumentType(str, enum.Enum):
    """文档类型枚举"""
    PDF = "pdf"
    TXT = "txt"
    MD = "md"
    DOCX = "docx"
    CSV = "csv"
    JSON = "json"


class ProcessingStatus(str, enum.Enum):
    """处理状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Document(Base):
    """文档模型"""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    uploader_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # 字节
    file_type = Column(String(50))
    document_type = Column(Enum(DocumentType))
    status = Column(Enum(ProcessingStatus), default=ProcessingStatus.PENDING)
    title = Column(String(255))
    description = Column(Text)
    chunk_count = Column(Integer, default=0)
    error_message = Column(Text)
    metadata = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    uploader = relationship("User", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Document(id={self.id}, filename='{self.filename}')>"


class DocumentChunk(Base):
    """文档块模型 - 用于RAG检索"""
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    embedding_id = Column(String(255))  # ChromaDB中的向量ID
    page_number = Column(Integer)
    metadata = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    document = relationship("Document", back_populates="chunks")
    
    def __repr__(self):
        return f"<DocumentChunk(id={self.id}, index={self.chunk_index})>"


class KnowledgeEntity(Base):
    """知识实体模型 - 用于GraphRAG"""
    __tablename__ = "knowledge_entities"
    
    id = Column(Integer, primary_key=True, index=True)
    entity_id = Column(String(100), unique=True, index=True)  # Neo4j中的节点ID
    entity_type = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    properties = Column(JSON)
    source_document_id = Column(Integer, ForeignKey("documents.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<KnowledgeEntity(id={self.id}, name='{self.name}')>"


class KnowledgeRelation(Base):
    """知识关系模型 - 用于GraphRAG"""
    __tablename__ = "knowledge_relations"
    
    id = Column(Integer, primary_key=True, index=True)
    relation_id = Column(String(100), unique=True, index=True)  # Neo4j中的关系ID
    source_entity_id = Column(String(100), nullable=False)
    target_entity_id = Column(String(100), nullable=False)
    relation_type = Column(String(50), nullable=False)
    properties = Column(JSON)
    confidence = Column(Float, default=1.0)
    source_document_id = Column(Integer, ForeignKey("documents.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<KnowledgeRelation(id={self.id}, type='{self.relation_type}')>"