"""
知识库模型
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import enum
from ..core.database import Base


class DocumentStatus(enum.Enum):
    """文档状态"""
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Document(Base):
    """文档表"""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True, comment='文档ID')
    title = Column(String(200), nullable=False, comment='文档标题')
    filename = Column(String(200), nullable=False, comment='文件名')
    file_path = Column(String(500), nullable=False, comment='文件路径')
    file_size = Column(Integer, nullable=True, comment='文件大小(字节)')
    file_type = Column(String(50), nullable=False, comment='文件类型')
    
    # 处理状态
    status = Column(String(20), default=DocumentStatus.PROCESSING.value, comment='处理状态')
    chunk_count = Column(Integer, default=0, comment='分块数量')
    
    # 元数据
    description = Column(Text, nullable=True, comment='文档描述')
    category = Column(String(100), nullable=True, comment='文档分类')
    tags = Column(String(500), nullable=True, comment='标签JSON')
    meta_data = Column(Text, nullable=True, comment='元数据JSON')
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment='更新时间')
    
    # 关系
    chunks = relationship("KnowledgeChunk", back_populates="document", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f'<Document {self.title}>'


class KnowledgeChunk(Base):
    """知识块表"""
    __tablename__ = "knowledge_chunks"
    
    id = Column(Integer, primary_key=True, index=True, comment='知识块ID')
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False, index=True, comment='文档ID')
    chunk_index = Column(Integer, nullable=False, comment='块索引')
    content = Column(Text, nullable=False, comment='内容')
    
    # 向量相关
    vector_id = Column(String(100), unique=True, index=True, nullable=True, comment='向量数据库ID')
    embedding_model = Column(String(100), nullable=True, comment='嵌入模型')
    
    # 元数据
    page_number = Column(Integer, nullable=True, comment='页码')
    meta_data = Column(Text, nullable=True, comment='元数据JSON')
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')
    
    # 关系
    document = relationship("Document", back_populates="chunks")
    
    def __repr__(self):
        return f'<KnowledgeChunk {self.id}>'