"""
对话和消息相关的Pydantic Schemas
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from ..models.conversation import ConversationStatus, MessageRole


class ConversationBase(BaseModel):
    """对话基础Schema"""
    title: str = Field(default="新对话", max_length=200, description="对话标题")


class ConversationCreate(ConversationBase):
    """对话创建Schema"""
    pass


class ConversationUpdate(BaseModel):
    """对话更新Schema"""
    title: Optional[str] = Field(None, max_length=200)
    status: Optional[ConversationStatus] = None


class ConversationResponse(ConversationBase):
    """对话响应Schema"""
    id: int
    user_id: int
    status: ConversationStatus
    session_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    message_count: int = 0
    
    model_config = ConfigDict(from_attributes=True)


class MessageBase(BaseModel):
    """消息基础Schema"""
    content: str = Field(..., min_length=1, description="消息内容")
    role: MessageRole = Field(..., description="消息角色")


class MessageCreate(MessageBase):
    """消息创建Schema"""
    conversation_id: Optional[int] = None


class MessageResponse(MessageBase):
    """消息响应Schema"""
    id: int
    conversation_id: int
    user_id: int
    metadata: Optional[str] = None
    tokens_used: int = 0
    similarity_score: Optional[float] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ChatRequest(BaseModel):
    """聊天请求Schema"""
    message: str = Field(..., min_length=1, description="用户消息")
    conversation_id: Optional[int] = Field(None, description="对话ID，如果为空则创建新对话")
    use_rag: bool = Field(True, description="是否使用RAG")
    use_graphrag: bool = Field(True, description="是否使用GraphRAG")
    stream: bool = Field(False, description="是否使用流式响应")


class ChatResponse(BaseModel):
    """聊天响应Schema"""
    conversation_id: int
    message_id: int
    role: MessageRole
    content: str
    sources: Optional[List[dict]] = Field(default_factory=list, description="检索到的来源")
    metadata: Optional[dict] = None
    tokens_used: int = 0
    created_at: datetime


class ChatStreamChunk(BaseModel):
    """流式聊天响应块"""
    type: str = Field(..., description="chunk类型: content, metadata, error, done")
    content: Optional[str] = None
    conversation_id: Optional[int] = None
    message_id: Optional[int] = None
    metadata: Optional[dict] = None