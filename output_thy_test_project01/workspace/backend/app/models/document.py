from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base

class DocumentStatus(str, enum.Enum):
    """文档状态枚举"""
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    FAILED = 'failed'

class DocumentType(str, enum.Enum):
    """文档类型枚举"""
    PDF = 'pdf'
    TXT = 'txt'
    MD = 'markdown'
    DOCX = 'docx'
    HTML = 'html'

class KnowledgeBase(Base):
    """知识库模型"""
    __tablename__ = 'knowledge_bases'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    owner_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    is_public = Column(Integer, default=0)  # 0:私有, 1:公开
    settings = Column(JSON, default={})  # 存储知识库配置
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    owner = relationship('User', back_populates='knowledge_bases')
    documents = relationship('Document', back_populates='knowledge_base', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<KnowledgeBase {self.name}>'

class Document(Base):
    """文档模型"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    filename = Column(String(200), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # 字节
    file_type = Column(SQLEnum(DocumentType), nullable=False)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.PROCESSING)
    chunk_count = Column(Integer, default=0)  # 分块数量
    metadata = Column(JSON, default={})  # 存储文档元数据
    error_message = Column(Text)  # 处理错误信息
    
    knowledge_base_id = Column(Integer, ForeignKey('knowledge_bases.id'), nullable=False)
    uploaded_by = Column(Integer, ForeignKey('users.id'))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # 关系
    knowledge_base = relationship('KnowledgeBase', back_populates='documents')
    chunks = relationship('DocumentChunk', back_populates='document', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Document {self.title}>'

class DocumentChunk(Base):
    """文档分块模型"""
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    chunk_index = Column(Integer, nullable=False)  # 分块序号
    content = Column(Text, nullable=False)
    embedding_id = Column(String(100))  # 向量数据库中的ID
    metadata = Column(JSON, default={})
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    document = relationship('Document', back_populates='chunks')
    
    def __repr__(self):
        return f'<DocumentChunk {self.document_id}-{self.chunk_index}>'