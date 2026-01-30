"""
对话相关的Pydantic模式
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ConversationBase(BaseModel):
    """对话基础模式"""
    title: Optional[str] = Field(None, max_length=255, description='会话标题')


class ConversationCreate(ConversationBase):
    """对话创建模式"""
    pass


class ConversationUpdate(BaseModel):
    """对话更新模式"""
    title: Optional[str] = None
    status: Optional[str] = None


class Conversation(ConversationBase):
    """对话响应模式"""
    id: int
    user_id: int
    session_id: str
    status: str
    message_count: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class MessageBase(BaseModel):
    """消息基础模式"""
    content: str = Field(..., min_length=1, description='消息内容')
    role: str = Field(..., pattern='^(user|assistant|system)$', description='角色类型')


class MessageCreate(MessageBase):
    """消息创建模式"""
    conversation_id: Optional[int] = None


class Message(MessageBase):
    """消息响应模式"""
    id: int
    conversation_id: int
    retrieved_documents: Optional[str]
    retrieved_chunks: Optional[str]
    graph_entities: Optional[str]
    graph_relations: Optional[str]
    relevance_score: Optional[float]
    confidence_score: Optional[float]
    sentiment: Optional[str]
    prompt_tokens: Optional[int]
    completion_tokens: Optional[int]
    total_tokens: Optional[int]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    """聊天请求模式"""
    message: str = Field(..., min_length=1, description='用户消息')
    conversation_id: Optional[int] = Field(None, description='会话ID（如果为空则创建新会话）')
    use_rag: bool = Field(True, description='是否使用RAG')
    use_graph_rag: bool = Field(True, description='是否使用GraphRAG')
    top_k: int = Field(5, ge=1, le=10, description='检索的文档数量')


class ChatResponse(BaseModel):
    """聊天响应模式"""
    conversation_id: int
    message_id: int
    session_id: str
    response: str
    sources: List[Dict[str, Any]] = Field(default_factory=list, description='参考来源')
    graph_info: Optional[Dict[str, Any]] = Field(None, description='图信息')
    metrics: Dict[str, Any] = Field(default_factory=dict, description='性能指标')
    created_at: datetime


class RAGResult(BaseModel):
    """RAG检索结果"""
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    relevance_scores: List[float]
    context_used: str
    graph_context: Optional[str] = None