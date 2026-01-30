"""
数据模型定义
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime


class ChatRequest(BaseModel):
    """聊天请求模型"""
    query: str = Field(..., description="用户问题")
    use_graph: bool = Field(True, description="是否使用图增强检索")
    history: Optional[List[Dict[str, str]]] = Field(None, description="对话历史")


class ChatResponse(BaseModel):
    """聊天响应模型"""
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    timestamp: datetime = Field(default_factory=datetime.now)


class KnowledgeRequest(BaseModel):
    """知识添加请求模型"""
    text: str = Field(..., description="知识文本")
    metadata: Optional[Dict[str, Any]] = Field(None, description="元数据")


class BatchKnowledgeRequest(BaseModel):
    """批量知识添加请求模型"""
    documents: List[Dict[str, Any]] = Field(..., description="文档列表")


class DocumentUploadResponse(BaseModel):
    """文档上传响应模型"""
    status: str
    message: str
    filename: str
    document_id: Optional[str] = None


class SystemStats(BaseModel):
    """系统统计模型"""
    rag_documents: int
    graph_nodes: int
    graph_edges: int
    entity_count: int
    document_count: int


class ErrorResponse(BaseModel):
    """错误响应模型"""
    detail: str
    status_code: int = 500


class EntityExtraction(BaseModel):
    """实体提取模型"""
    name: str
    type: str
    description: Optional[str] = None


class RelationTriple(BaseModel):
    """关系三元组模型"""
    head: str
    relation: str
    tail: str


class GraphData(BaseModel):
    """图谱数据模型"""
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]