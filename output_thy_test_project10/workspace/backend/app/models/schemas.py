"""
Pydantic数据模型定义
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field


# ==================== 认证相关 ====================
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=100)


class UserLogin(BaseModel):
    username: str
    password: str


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None


class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ==================== 聊天相关 ====================
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    conversation_id: Optional[int] = None
    use_rag: bool = True
    rag_type: str = "hybrid"  # 'hybrid', 'vector', 'graph'


class SourceDocument(BaseModel):
    content: str
    metadata: Dict[str, Any]
    score: float


class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceDocument] = []
    confidence_score: Optional[float] = None
    rag_type: Optional[str] = None
    conversation_id: int
    message_id: int


class MessageResponse(BaseModel):
    id: int
    role: str
    content: str
    rag_type: Optional[str] = None
    sources: Optional[List[Dict[str, Any]]] = None
    confidence_score: Optional[float] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationResponse(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int
    
    class Config:
        from_attributes = True


# ==================== 文档相关 ====================
class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    file_size: int
    status: str
    chunk_count: Optional[int] = None
    error_message: Optional[str] = None
    created_at: datetime
    processed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class DocumentCreate(BaseModel):
    title: str
    content: str
    category: Optional[str] = None
    tags: Optional[List[str]] = None


# ==================== 通用响应 ====================
class HealthResponse(BaseModel):
    status: str
    version: str
    services: Dict[str, Any]