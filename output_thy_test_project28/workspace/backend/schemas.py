from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# 用户相关Schema
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6, max_length=100)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None


class UserResponse(UserBase):
    id: int
    is_active: bool
    is_admin: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# 认证相关Schema
class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int


class TokenData(BaseModel):
    username: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


# 聊天相关Schema
class MessageBase(BaseModel):
    content: str = Field(..., min_length=1, max_length=5000)
    role: str = Field(..., pattern='^(user|assistant)$')


class MessageCreate(MessageBase):
    session_id: str
    metadata: Optional[Dict[str, Any]] = {}


class MessageResponse(MessageBase):
    id: int
    session_id: str
    user_id: int
    metadata: Dict[str, Any]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatSessionBase(BaseModel):
    title: Optional[str] = '新对话'


class ChatSessionCreate(ChatSessionBase):
    pass


class ChatSessionResponse(ChatSessionBase):
    id: int
    session_id: str
    user_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    message_count: Optional[int] = 0
    
    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    session_id: Optional[str] = None
    use_rag: bool = True
    use_graph_rag: bool = True


class ChatResponse(BaseModel):
    message: str
    session_id: str
    sources: Optional[List[Dict[str, Any]]] = []
    confidence: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = {}


# 知识库相关Schema
class KnowledgeDocumentBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str
    category: Optional[str] = None
    tags: Optional[List[str]] = []


class KnowledgeDocumentCreate(KnowledgeDocumentBase):
    pass


class KnowledgeDocumentUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    is_active: Optional[bool] = None


class KnowledgeDocumentResponse(KnowledgeDocumentBase):
    id: int
    file_path: Optional[str] = None
    file_type: Optional[str] = None
    is_active: bool
    chunk_count: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class DocumentUploadResponse(BaseModel):
    document_id: int
    filename: str
    chunk_count: int
    message: str


# RAG相关Schema
class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    filters: Optional[Dict[str, Any]] = {}


class RAGQueryResponse(BaseModel):
    query: str
    results: List[Dict[str, Any]]
    total_results: int
    search_time: float


# GraphRAG相关Schema
class GraphQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    max_depth: int = Field(default=2, ge=1, le=5)
    limit: int = Field(default=10, ge=1, le=50)


class GraphQueryResponse(BaseModel):
    query: str
    nodes: List[Dict[str, Any]]
    relationships: List[Dict[str, Any]]
    paths: List[List[Dict[str, Any]]]
    total_nodes: int
    total_relationships: int


# 分析相关Schema
class AnalyticsMetrics(BaseModel):
    total_users: int
    active_sessions: int
    total_messages: int
    avg_response_time: float
    satisfaction_rate: Optional[float] = None


class ChatAnalytics(BaseModel):
    session_id: str
    message_count: int
    start_time: datetime
    end_time: Optional[datetime] = None
    satisfaction_score: Optional[float] = None
    sentiment: Optional[str] = None
    resolved: bool = False


class SystemMetrics(BaseModel):
    metric_name: str
    metric_value: float
    metadata: Optional[Dict[str, Any]] = {}
    timestamp: datetime


# 通用响应Schema
class StandardResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Any] = None


class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[Any]