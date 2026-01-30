'''
Pydantic数据模型定义
'''
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime

# ========== 用户相关 ==========
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: Optional[str] = None

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)

class UserLogin(BaseModel):
    username: str
    password: str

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
    user: UserResponse

# ========== 知识库相关 ==========
class KnowledgeBaseBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    category: Optional[str] = None

class KnowledgeBaseCreate(KnowledgeBaseBase):
    pass

class KnowledgeBaseResponse(KnowledgeBaseBase):
    id: int
    is_active: bool
    created_by: int
    created_at: datetime
    document_count: int = 0
    
    class Config:
        from_attributes = True

# ========== 文档相关 ==========
class DocumentBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: str

class DocumentCreate(DocumentBase):
    knowledge_base_id: int
    file_type: Optional[str] = None
    file_size: Optional[int] = None

class DocumentResponse(DocumentBase):
    id: int
    knowledge_base_id: int
    file_type: Optional[str]
    chunk_count: int
    is_active: bool
    uploaded_at: datetime
    
    class Config:
        from_attributes = True

# ========== 对话相关 ==========
class ConversationBase(BaseModel):
    title: Optional[str] = None

class ConversationCreate(ConversationBase):
    pass

class ConversationResponse(ConversationBase):
    id: int
    user_id: int
    is_active: bool
    created_at: datetime
    message_count: int = 0
    
    class Config:
        from_attributes = True

class MessageBase(BaseModel):
    content: str = Field(..., min_length=1)

class MessageCreate(MessageBase):
    conversation_id: int

class MessageResponse(MessageBase):
    id: int
    conversation_id: int
    role: str
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

# ========== 聊天相关 ==========
class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[int] = None
    use_rag: bool = True
    use_graph: bool = True
    knowledge_base_ids: Optional[List[int]] = None

class ChatResponse(BaseModel):
    answer: str
    conversation_id: int
    message_id: int
    sources: List[Dict[str, Any]] = []
    graph_context: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = {}

# ========== 搜索相关 ==========
class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    knowledge_base_id: Optional[int] = None
    top_k: int = Field(default=5, ge=1, le=20)

class SearchResult(BaseModel):
    content: str
    metadata: Dict[str, Any]
    score: float

# ========== 知识图谱相关 ==========
class GraphSearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    max_depth: int = Field(default=2, ge=1, le=4)

class GraphEntity(BaseModel):
    id: str
    name: str
    type: str
    description: Optional[str] = None

class GraphRelation(BaseModel):
    source: str
    target: str
    type: str
    description: Optional[str] = None

class GraphData(BaseModel):
    nodes: List[GraphEntity]
    relationships: List[GraphRelation]

class GraphStatistics(BaseModel):
    total_entities: int
    total_relations: int
    entity_types: List[Dict[str, Any]]
    relation_types: List[Dict[str, Any]]

# ========== 通用响应 ==========
class ResponseModel(BaseModel):
    code: int = 200
    message: str = 'success'
    data: Optional[Any] = None

class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int