from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime

# 用户相关模型
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = None

class UserResponse(UserBase):
    id: int
    is_active: bool
    is_admin: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = 'bearer'

class TokenData(BaseModel):
    username: Optional[str] = None

# 会话相关模型
class ConversationBase(BaseModel):
    title: str = '新对话'

class ConversationCreate(ConversationBase):
    pass

class ConversationResponse(ConversationBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

# 消息相关模型
class MessageSource(BaseModel):
    content: str
    score: float
    metadata: dict = {}

class MessageBase(BaseModel):
    content: str = Field(..., min_length=1)

class MessageCreate(MessageBase):
    conversation_id: int
    use_rag: bool = True
    rag_type: str = 'hybrid'  # 'vector', 'graph', 'hybrid'

class MessageResponse(MessageBase):
    id: int
    conversation_id: int
    role: str
    created_at: datetime
    sources: Optional[List[MessageSource]] = []
    rag_type: Optional[str] = None
    confidence_score: Optional[int] = None
    
    class Config:
        from_attributes = True

# 聊天请求和响应
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: Optional[int] = None
    use_rag: bool = True
    rag_type: str = 'hybrid'

class ChatResponse(BaseModel):
    message: str
    conversation_id: int
    message_id: int
    sources: List[dict] = []
    rag_type: str
    confidence_score: int

# 文档相关模型
class DocumentBase(BaseModel):
    filename: str

class DocumentUpload(DocumentBase):
    pass

class DocumentResponse(DocumentBase):
    id: int
    original_filename: str
    file_size: int
    file_type: str
    status: str
    chunk_count: int
    created_at: datetime
    
    class Config:
        from_attributes = True

class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int

# 知识库相关模型
class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)
    search_type: str = 'hybrid'  # 'vector', 'graph', 'hybrid'

class KnowledgeSearchResult(BaseModel):
    content: str
    score: float
    source: str
    metadata: dict = {}

# 统计相关模型
class SystemStats(BaseModel):
    total_users: int
    total_conversations: int
    total_messages: int
    total_documents: int
    active_users: int

# 健康检查
class HealthCheck(BaseModel):
    status: str
    version: str
    database: str
    vector_db: str
    graph_db: str