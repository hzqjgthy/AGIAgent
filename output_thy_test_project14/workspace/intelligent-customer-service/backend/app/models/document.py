"""
文档模型
"""

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from app.db.database import Base


class DocumentStatus(str, enum.Enum):
    """文档状态"""
    UPLOADING = 'uploading'
    PROCESSING = 'processing'
    INDEXING = 'indexing'
    READY = 'ready'
    ERROR = 'error'


class Document(Base):
    """文档表"""
    __tablename__ = 'documents'
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # 文件大小（字节）
    file_type = Column(String(50))  # pdf, docx, txt, md等
    mime_type = Column(String(100))
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.UPLOADING)
    chunk_count = Column(Integer, default=0)  # 分块数量
    vector_count = Column(Integer, default=0)  # 向量数量
    error_message = Column(Text)
    
    # 元数据
    metadata = Column(Text)  # JSON格式存储额外元数据
    tags = Column(String(500))  # 逗号分隔的标签
    
    # 上传者信息
    uploaded_by = Column(Integer, ForeignKey('users.id'))
    
    # 时间戳
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    indexed_at = Column(DateTime(timezone=True))
    
    # 关系
    uploader = relationship('User', backref='documents')
    
    def __repr__(self):
        return f'<Document {self.title}>'


class DocumentChunk(Base):
    """文档分块表"""
    __tablename__ = 'document_chunks'
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey('documents.id'), nullable=False)
    chunk_index = Column(Integer, nullable=False)  # 分块序号
    content = Column(Text, nullable=False)
    metadata = Column(Text)  # JSON格式
    
    # 向量相关
    vector_id = Column(String(255))  # ChromaDB中的向量ID
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # 关系
    document = relationship('Document', backref='chunks')
    
    def __repr__(self):
        return f'<DocumentChunk {self.document_id}-{self.chunk_index}>'


class KnowledgeBase(Base):
    """知识库表"""
    __tablename__ = 'knowledge_bases'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    is_active = Column(Integer, default=1)
    
    # 配置
    embedding_model = Column(String(100), default='text-embedding-ada-002')
    chunk_size = Column(Integer, default=500)
    chunk_overlap = Column(Integer, default=50)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f'<KnowledgeBase {self.name}>'