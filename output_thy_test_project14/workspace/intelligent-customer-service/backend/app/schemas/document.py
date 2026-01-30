"""
文档相关的Pydantic模式
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class DocumentStatus(str, Enum):
    """文档状态枚举"""
    UPLOADING = 'uploading'
    PROCESSING = 'processing'
    INDEXING = 'indexing'
    READY = 'ready'
    ERROR = 'error'


class DocumentBase(BaseModel):
    """文档基础模式"""
    title: str = Field(..., min_length=1, max_length=255, description='文档标题')
    description: Optional[str] = Field(None, description='文档描述')
    tags: Optional[str] = Field(None, description='标签（逗号分隔）')


class DocumentCreate(DocumentBase):
    """文档创建模式"""
    pass


class DocumentUpdate(BaseModel):
    """文档更新模式"""
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[str] = None


class Document(DocumentBase):
    """文档响应模式"""
    id: int
    filename: str
    file_path: str
    file_size: int
    file_type: str
    mime_type: str
    status: DocumentStatus
    chunk_count: int
    vector_count: int
    error_message: Optional[str]
    uploaded_by: int
    created_at: datetime
    updated_at: Optional[datetime]
    indexed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class DocumentChunk(BaseModel):
    """文档分块模式"""
    id: int
    document_id: int
    chunk_index: int
    content: str
    metadata: Optional[str]
    vector_id: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class KnowledgeBaseCreate(BaseModel):
    """知识库创建模式"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    embedding_model: str = 'text-embedding-ada-002'
    chunk_size: int = 500
    chunk_overlap: int = 50


class KnowledgeBase(BaseModel):
    """知识库响应模式"""
    id: int
    name: str
    description: Optional[str]
    is_active: int
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True