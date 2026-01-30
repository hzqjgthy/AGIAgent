"""
数据模型定义
包含请求和响应的数据结构
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class MessageType(str, Enum):
    """消息类型枚举"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class ChatRequest(BaseModel):
    """聊天请求"""
    message: str = Field(..., description="用户消息", min_length=1, max_length=5000)
    session_id: Optional[str] = Field(None, description="会话ID")
    use_rag: bool = Field(True, description="是否使用RAG检索")
    use_graph: bool = Field(True, description="是否使用图谱检索")
    stream: bool = Field(False, description="是否流式输出")


class ChatResponse(BaseModel):
    """聊天响应"""
    message: str = Field(..., description="助手回复")
    session_id: str = Field(..., description="会话ID")
    sources: List[Dict[str, Any]] = Field(default_factory=list, description="来源信息")
    confidence: float = Field(default=0.0, description="置信度")
    timestamp: datetime = Field(default_factory=datetime.now)


class DocumentUpload(BaseModel):
    """文档上传元数据"""
    title: str = Field(..., description="文档标题")
    category: Optional[str] = Field(None, description="文档分类")
    tags: List[str] = Field(default_factory=list, description="标签")
    description: Optional[str] = Field(None, description="文档描述")


class DocumentInfo(BaseModel):
    """文档信息"""
    id: str
    title: str
    category: Optional[str] = None
    tags: List[str] = []
    chunk_count: int = 0
    upload_time: datetime
    file_size: int


class KnowledgeSearchRequest(BaseModel):
    """知识库搜索请求"""
    query: str = Field(..., description="搜索查询", min_length=1)
    top_k: int = Field(5, description="返回结果数量", ge=1, le=20)
    filters: Optional[Dict[str, Any]] = Field(None, description="过滤条件")


class KnowledgeSearchResult(BaseModel):
    """知识库搜索结果"""
    content: str
    score: float
    metadata: Dict[str, Any]
    source: str


class GraphEntity(BaseModel):
    """图谱实体"""
    id: str
    name: str
    type: str
    properties: Dict[str, Any] = {}


class GraphRelation(BaseModel):
    """图谱关系"""
    source: str
    target: str
    relation: str
    properties: Dict[str, Any] = {}


class GraphSearchResult(BaseModel):
    """图谱搜索结果"""
    entities: List[GraphEntity]
    relations: List[GraphRelation]
    paths: List[List[str]]


class SessionInfo(BaseModel):
    """会话信息"""
    session_id: str
    user_id: Optional[str] = None
    created_at: datetime
    last_active: datetime
    message_count: int = 0


class FeedbackRequest(BaseModel):
    """反馈请求"""
    session_id: str
    message_id: str
    rating: int = Field(..., ge=1, le=5, description="评分1-5")
    comment: Optional[str] = Field(None, description="评论")


class AnalyticsData(BaseModel):
    """分析数据"""
    total_sessions: int
    total_messages: int
    avg_response_time: float
    satisfaction_rate: float
    top_queries: List[Dict[str, Any]]
    daily_stats: List[Dict[str, Any]]