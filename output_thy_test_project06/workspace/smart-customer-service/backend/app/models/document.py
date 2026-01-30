from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.database import Base
import enum

class DocumentStatus(str, enum.Enum):
    """文档状态枚举"""
    UPLOADING = 'uploading'
    PROCESSING = 'processing'
    READY = 'ready'
    ERROR = 'error'

class DocumentType(str, enum.Enum):
    """文档类型枚举"""
    PDF = 'pdf'
    DOCX = 'docx'
    TXT = 'txt'
    MD = 'md'
    HTML = 'html'
    JSON = 'json'

class Document(Base):
    """文档模型"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # 字节
    file_type = Column(String(50))
    mime_type = Column(String(100))
    
    # 处理状态
    status = Column(String(50), default=DocumentStatus.UPLOADING)
    processing_status = Column(Text)  # JSON格式的处理状态详情
    error_message = Column(Text)
    
    # 文档元数据
    title = Column(String(500))
    author = Column(String(200))
    subject = Column(String(200))
    keywords = Column(Text)
    page_count = Column(Integer)
    word_count = Column(Integer)
    
    # 向量化信息
    embedding_model = Column(String(100))
    embedding_dimension = Column(Integer)
    is_indexed = Column(Boolean, default=False)
    
    # 用户信息
    uploaded_by = Column(Integer, ForeignKey('users.id'))
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    indexed_at = Column(DateTime(timezone=True))
    
    # 关系
    chunks = relationship('DocumentChunk', back_populates='document', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Document {self.filename}>'

class DocumentChunk(Base):
    """文档分块模型"""
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    
    # 元数据
    page_number = Column(Integer)
    start_char = Column(Integer)
    end_char = Column(Integer)
    token_count = Column(Integer)
    
    # 向量ID（在ChromaDB中的ID）
    vector_id = Column(String(100), index=True)
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    document = relationship('Document', back_populates='chunks')
    
    def __repr__(self):
        return f'<DocumentChunk {self.id} of Document {self.document_id}>'