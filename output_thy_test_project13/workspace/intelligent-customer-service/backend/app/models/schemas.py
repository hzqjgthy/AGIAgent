"""
Pydantic schemas定义
用于请求验证和响应序列化
"""

from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional, List, Dict, Any, Generic, TypeVar
from datetime import datetime
from uuid import UUID
from enum import Enum


class UserRole(str, Enum):
    """用户角色"""
    ADMIN = "admin"
    USER = "user"
    MANAGER = "manager"


class TicketStatus(str, Enum):
    """工单状态"""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketPriority(str, Enum):
    """工单优先级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


# ============ 用户相关 Schemas ============

class UserBase(BaseModel):
    """用户基础模型"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    email: EmailStr = Field(..., description="邮箱地址")
    full_name: Optional[str] = Field(None, max_length=100, description="全名")
    role: UserRole = Field(default=UserRole.USER, description="用户角色")


class UserCreate(UserBase):
    """用户创建模型"""
    password: str = Field(..., min_length=6, max_length=100, description="密码")


class UserUpdate(BaseModel):
    """用户更新模型"""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    """用户响应模型"""
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    """用户登录模型"""
    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class Token(BaseModel):
    """JWT令牌模型"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


# ============ 知识库相关 Schemas ============

class KnowledgeBaseBase(BaseModel):
    """知识库基础模型"""
    name: str = Field(..., min_length=1, max_length=100, description="知识库名称")
    description: Optional[str] = Field(None, description="知识库描述")
    is_public: bool = Field(default=False, description="是否公开")


class KnowledgeBaseCreate(KnowledgeBaseBase):
    """知识库创建模型"""
    pass


class KnowledgeBaseUpdate(BaseModel):
    """知识库更新模型"""
    name: Optional[str] = None
    description: Optional[str] = None
    is_public: Optional[bool] = None


class KnowledgeBaseResponse(KnowledgeBaseBase):
    """知识库响应模型"""
    id: UUID
    owner_id: UUID
    created_at: datetime
    updated_at: datetime
    document_count: int = 0
    
    class Config:
        from_attributes = True


# ============ 文档相关 Schemas ============

class DocumentBase(BaseModel):
    """文档基础模型"""
    title: str = Field(..., min_length=1, max_length=255, description="文档标题")
    content: Optional[str] = Field(None, description="文档内容")


class DocumentCreate(DocumentBase):
    """文档创建模型"""
    kb_id: UUID = Field(..., description="知识库ID")


class DocumentUpdate(BaseModel):
    """文档更新模型"""
    title: Optional[str] = None
    content: Optional[str] = None


class DocumentResponse(DocumentBase):
    """文档响应模型"""
    id: UUID
    kb_id: UUID
    file_path: Optional[str]
    file_type: Optional[str]
    file_size: Optional[int]
    status: str
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ============ 对话相关 Schemas ============

class MessageBase(BaseModel):
    """消息基础模型"""
    role: str = Field(..., description="角色：user或assistant")
    content: str = Field(..., description="消息内容")


class MessageCreate(MessageBase):
    """消息创建模型"""
    conversation_id: UUID = Field(..., description="对话ID")


class MessageResponse(MessageBase):
    """消息响应模型"""
    id: UUID
    conversation_id: UUID
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ConversationBase(BaseModel):
    """对话基础模型"""
    title: Optional[str] = Field(None, max_length=255, description="对话标题")


class ConversationCreate(ConversationBase):
    """对话创建模型"""
    pass


class ConversationUpdate(BaseModel):
    """对话更新模型"""
    title: Optional[str] = None
    status: Optional[str] = None


class ConversationResponse(ConversationBase):
    """对话响应模型"""
    id: UUID
    user_id: UUID
    status: str
    metadata: Optional[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    messages: List[MessageResponse] = []
    
    class Config:
        from_attributes = True


# ============ RAG相关 Schemas ============

class RAGQueryRequest(BaseModel):
    """RAG查询请求"""
    query: str = Field(..., min_length=1, description="查询问题")
    kb_id: Optional[UUID] = Field(None, description="知识库ID，如果为None则搜索所有知识库")
    top_k: int = Field(default=5, ge=1, le=20, description="返回结果数量")
    use_graph: bool = Field(default=False, description="是否使用GraphRAG")
    conversation_id: Optional[UUID] = Field(None, description="对话ID，用于多轮对话")


class RAGQueryResponse(BaseModel):
    """RAG查询响应"""
    answer: str = Field(..., description="AI回答")
    sources: List[Dict[str, Any]] = Field(default_factory=list, description="来源文档")
    confidence: float = Field(..., description="置信度")
    reasoning: Optional[str] = Field(None, description="推理过程")


class DocumentChunkResponse(BaseModel):
    """文档分块响应"""
    id: UUID
    doc_id: UUID
    chunk_index: int
    content: str
    similarity: float
    metadata: Optional[Dict[str, Any]]
    
    class Config:
        from_attributes = True


# ============ GraphRAG相关 Schemas ============

class GraphEntityBase(BaseModel):
    """图实体基础模型"""
    name: str = Field(..., description="实体名称")
    entity_type: Optional[str] = Field(None, description="实体类型")
    description: Optional[str] = Field(None, description="实体描述")
    properties: Optional[Dict[str, Any]] = Field(default_factory=dict, description="实体属性")


class GraphEntityCreate(GraphEntityBase):
    """图实体创建模型"""
    kb_id: UUID = Field(..., description="知识库ID")


class GraphEntityResponse(GraphEntityBase):
    """图实体响应模型"""
    id: UUID
    kb_id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


class GraphRelationBase(BaseModel):
    """图关系基础模型"""
    source_entity_id: UUID = Field(..., description="源实体ID")
    target_entity_id: UUID = Field(..., description="目标实体ID")
    relation_type: str = Field(..., description="关系类型")
    properties: Optional[Dict[str, Any]] = Field(default_factory=dict, description="关系属性")


class GraphRelationCreate(GraphRelationBase):
    """图关系创建模型"""
    kb_id: UUID = Field(..., description="知识库ID")


class GraphRelationResponse(GraphRelationBase):
    """图关系响应模型"""
    id: UUID
    kb_id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


class GraphQueryRequest(BaseModel):
    """图查询请求"""
    query: str = Field(..., description="自然语言查询")
    kb_id: UUID = Field(..., description="知识库ID")
    max_depth: int = Field(default=3, ge=1, le=5, description="最大深度")


class GraphQueryResponse(BaseModel):
    """图查询响应"""
    entities: List[GraphEntityResponse] = Field(default_factory=list)
    relations: List[GraphRelationResponse] = Field(default_factory=list)
    paths: List[List[Dict[str, Any]]] = Field(default_factory=list)


# ============ 工单相关 Schemas ============

class TicketBase(BaseModel):
    """工单基础模型"""
    subject: str = Field(..., min_length=1, max_length=255, description="工单主题")
    description: Optional[str] = Field(None, description="工单描述")
    priority: TicketPriority = Field(default=TicketPriority.MEDIUM, description="优先级")


class TicketCreate(TicketBase):
    """工单创建模型"""
    pass


class TicketUpdate(BaseModel):
    """工单更新模型"""
    subject: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[TicketPriority] = None
    status: Optional[TicketStatus] = None
    assigned_to: Optional[UUID] = None


class TicketResponse(TicketBase):
    """工单响应模型"""
    id: UUID
    user_id: UUID
    status: TicketStatus
    assigned_to: Optional[UUID]
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# ============ 反馈相关 Schemas ============

class FeedbackBase(BaseModel):
    """反馈基础模型"""
    rating: int = Field(..., ge=1, le=5, description="评分1-5")
    comment: Optional[str] = Field(None, description="评论内容")


class FeedbackCreate(FeedbackBase):
    """反馈创建模型"""
    message_id: UUID = Field(..., description="消息ID")


class FeedbackResponse(FeedbackBase):
    """反馈响应模型"""
    id: UUID
    message_id: UUID
    user_id: UUID
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ 通用 Schemas ============

class PaginationParams(BaseModel):
    """分页参数"""
    page: int = Field(default=1, ge=1, description="页码")
    page_size: int = Field(default=20, ge=1, le=100, description="每页数量")


class PaginatedResponse(BaseModel, Generic[TypeVar('T')]):
    """分页响应"""
    items: List[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    timestamp: datetime
    services: Dict[str, str]


class ErrorResponse(BaseModel):
    """错误响应"""
    detail: str
    error_code: Optional[str] = None
    extra: Optional[Dict[str, Any]] = None


# ============ 分析相关 Schemas ============

class AnalyticsOverview(BaseModel):
    """分析概览"""
    total_users: int
    total_conversations: int
    total_messages: int
    total_documents: int
    total_tickets: int
    avg_response_time: float
    satisfaction_rate: float


class DocumentUploadResponse(BaseModel):
    """文档上传响应"""
    document_id: UUID
    filename: str
    file_size: int
    status: str
    chunks_created: int
    message: str