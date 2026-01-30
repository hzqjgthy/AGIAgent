"""
GraphRAG服务数据模型
定义请求和响应的Pydantic模型
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum


# ========== 基础模型 ==========

class EntityType(str, Enum):
    """实体类型枚举"""
    PERSON = 'PERSON'           # 人物
    ORGANIZATION = 'ORGANIZATION'  # 组织
    PRODUCT = 'PRODUCT'         # 产品
    CONCEPT = 'CONCEPT'         # 概念
    LOCATION = 'LOCATION'       # 地点
    EVENT = 'EVENT'            # 事件
    TECHNOLOGY = 'TECHNOLOGY'   # 技术
    UNKNOWN = 'UNKNOWN'         # 未知


class RelationshipType(str, Enum):
    """关系类型枚举"""
    IS_A = 'IS_A'                     # 是一种
    PART_OF = 'PART_OF'               # 是一部分
    RELATED_TO = 'RELATED_TO'         # 相关
    USES = 'USES'                     # 使用
    IMPLEMENTS = 'IMPLEMENTS'         # 实现
    DEPENDS_ON = 'DEPENDS_ON'         # 依赖
    CAUSES = 'CAUSES'                 # 导致
    SOLVES = 'SOLVES'                 # 解决
    DEFINED_BY = 'DEFINED_BY'         # 定义为
    EXAMPLE_OF = 'EXAMPLE_OF'         # 是...的例子
    LOCATED_IN = 'LOCATED_IN'         # 位于
    WORKS_WITH = 'WORKS_WITH'         # 协作
    SIMILAR_TO = 'SIMILAR_TO'         # 相似
    CONTRASTS_WITH = 'CONTRASTS_WITH' # 对比
    PRECEDES = 'PRECEDES'            # 先于
    FOLLOWS = 'FOLLOWS'              # 后于
    UNKNOWN = 'UNKNOWN'               # 未知


# ========== 实体相关模型 ==========

class EntityModel(BaseModel):
    """实体基础模型"""
    name: str = Field(..., description='实体名称')
    type: str = Field(..., description='实体类型')
    description: Optional[str] = Field(None, description='实体描述')
    properties: Dict[str, Any] = Field(default_factory=dict, description='实体属性')
    confidence: float = Field(1.0, ge=0.0, le=1.0, description='置信度')
    
    class Config:
        json_schema_extra = {
            'example': {
                'name': 'Python',
                'type': 'TECHNOLOGY',
                'description': '一种编程语言',
                'properties': {'version': '3.9'},
                'confidence': 0.95
            }
        }


class EntityCreate(EntityModel):
    """创建实体请求模型"""
    source_document_id: Optional[int] = Field(None, description='来源文档ID')


class EntityResponse(EntityModel):
    """实体响应模型"""
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class EntityExtractRequest(BaseModel):
    """实体提取请求模型"""
    text: str = Field(..., description='要提取实体的文本', min_length=1)
    method: str = Field('nlp', description='提取方法: simple, nlp, llm')
    min_confidence: float = Field(0.5, ge=0.0, le=1.0, description='最小置信度')
    
    class Config:
        json_schema_extra = {
            'example': {
                'text': 'Python是一种流行的编程语言，广泛用于Web开发',
                'method': 'nlp',
                'min_confidence': 0.6
            }
        }


class EntityExtractResponse(BaseModel):
    """实体提取响应模型"""
    entities: List[EntityModel]
    extraction_time_ms: int
    method_used: str


# ========== 关系相关模型 ==========

class RelationshipModel(BaseModel):
    """关系基础模型"""
    source_entity_id: int = Field(..., description='源实体ID')
    target_entity_id: int = Field(..., description='目标实体ID')
    relationship_type: str = Field(..., description='关系类型')
    properties: Dict[str, Any] = Field(default_factory=dict, description='关系属性')
    confidence: float = Field(1.0, ge=0.0, le=1.0, description='置信度')
    
    class Config:
        json_schema_extra = {
            'example': {
                'source_entity_id': 1,
                'target_entity_id': 2,
                'relationship_type': 'USES',
                'properties': {'context': '开发工具'},
                'confidence': 0.9
            }
        }


class RelationshipCreate(RelationshipModel):
    """创建关系请求模型"""
    pass


class RelationshipResponse(RelationshipModel):
    """关系响应模型"""
    id: int
    is_active: bool
    created_at: datetime


class RelationshipExtractRequest(BaseModel):
    """关系提取请求模型"""
    source_entity: str = Field(..., description='源实体名称')
    target_entity: str = Field(..., description='目标实体名称')
    context: str = Field(..., description='上下文文本')
    method: str = Field('rule', description='提取方法: rule, llm')


class RelationshipExtractResponse(BaseModel):
    """关系提取响应模型"""
    relationships: List[RelationshipModel]
    extraction_time_ms: int


# ========== 图查询相关模型 ==========

class GraphQueryRequest(BaseModel):
    """图查询请求模型"""
    query: str = Field(..., description='查询文本', min_length=1)
    max_depth: int = Field(2, ge=1, le=5, description='最大遍历深度')
    limit: int = Field(10, ge=1, le=100, description='返回结果数量限制')
    include_properties: bool = Field(True, description='是否包含完整属性')
    
    class Config:
        json_schema_extra = {
            'example': {
                'query': 'Python是什么',
                'max_depth': 2,
                'limit': 10,
                'include_properties': True
            }
        }


class GraphNode(BaseModel):
    """图节点模型"""
    id: int
    name: str
    labels: List[str]
    properties: Dict[str, Any]
    distance: Optional[int] = Field(None, description='与起始节点的距离')


class GraphEdge(BaseModel):
    """图边模型"""
    id: int
    source: int
    target: int
    relationship_type: str
    properties: Dict[str, Any]


class GraphQueryResponse(BaseModel):
    """图查询响应模型"""
    query: str
    nodes: List[GraphNode]
    edges: List[GraphEdge]
    total_nodes: int
    total_edges: int
    search_time_ms: int
    extracted_entities: List[str]


# ========== 路径查找相关模型 ==========

class PathFindRequest(BaseModel):
    """路径查找请求模型"""
    entity1: str = Field(..., description='实体1名称')
    entity2: str = Field(..., description='实体2名称')
    max_length: int = Field(5, ge=1, le=10, description='最大路径长度')
    limit: int = Field(5, ge=1, le=20, description='返回路径数量限制')
    
    class Config:
        json_schema_extra = {
            'example': {
                'entity1': 'Python',
                'entity2': 'Django',
                'max_length': 5,
                'limit': 5
            }
        }


class PathNode(BaseModel):
    """路径节点模型"""
    name: str
    type: str


class PathEdge(BaseModel):
    """路径边模型"""
    type: str


class GraphPath(BaseModel):
    """图路径模型"""
    nodes: List[PathNode]
    relationships: List[PathEdge]
    length: int


class PathFindResponse(BaseModel):
    """路径查找响应模型"""
    entity1: str
    entity2: str
    paths: List[GraphPath]
    total_paths: int
    search_time_ms: int


# ========== 文档处理相关模型 ==========

class DocumentProcessRequest(BaseModel):
    """文档处理请求模型"""
    document_id: int = Field(..., description='文档ID')
    content: str = Field(..., description='文档内容')
    extract_entities: bool = Field(True, description='是否提取实体')
    extract_relationships: bool = Field(True, description='是否提取关系')
    create_graph_nodes: bool = Field(True, description='是否创建图节点')
    
    class Config:
        json_schema_extra = {
            'example': {
                'document_id': 1,
                'content': 'Python是一种编程语言...',
                'extract_entities': True,
                'extract_relationships': True,
                'create_graph_nodes': True
            }
        }


class DocumentProcessResponse(BaseModel):
    """文档处理响应模型"""
    document_id: int
    entities_extracted: int
    relationships_extracted: int
    nodes_created: int
    edges_created: int
    processing_time_ms: int
    status: str


# ========== 搜索相关模型 ==========

class KeywordSearchRequest(BaseModel):
    """关键词搜索请求模型"""
    keyword: str = Field(..., description='搜索关键词', min_length=1)
    entity_type: Optional[str] = Field(None, description='实体类型过滤')
    limit: int = Field(10, ge=1, le=100, description='返回结果数量限制')


class KeywordSearchResponse(BaseModel):
    """关键词搜索响应模型"""
    keyword: str
    results: List[EntityModel]
    total_results: int
    search_time_ms: int


# ========== 上下文相关模型 ==========

class EntityContextRequest(BaseModel):
    """实体上下文请求模型"""
    entity_name: str = Field(..., description='实体名称')
    context_size: int = Field(3, ge=1, le=10, description='上下文大小（邻居数量）')


class NeighborInfo(BaseModel):
    """邻居信息模型"""
    entity: str
    type: str
    direction: str  # 'incoming' or 'outgoing'


class EntityContextResponse(BaseModel):
    """实体上下文响应模型"""
    entity_name: str
    labels: List[str]
    properties: Dict[str, Any]
    neighbors: List[NeighborInfo]
    total_neighbors: int


# ========== 批量操作相关模型 ==========

class BatchEntityCreateRequest(BaseModel):
    """批量创建实体请求模型"""
    entities: List[EntityCreate]
    source_document_id: Optional[int] = None


class BatchEntityCreateResponse(BaseModel):
    """批量创建实体响应模型"""
    created_count: int
    failed_count: int
    entity_ids: List[int]


class BatchRelationshipCreateRequest(BaseModel):
    """批量创建关系请求模型"""
    relationships: List[RelationshipCreate]


class BatchRelationshipCreateResponse(BaseModel):
    """批量创建关系响应模型"""
    created_count: int
    failed_count: int
    relationship_ids: List[int]


# ========== 统计相关模型 ==========

class GraphStatistics(BaseModel):
    """图统计信息模型"""
    total_nodes: int
    total_edges: int
    node_types: Dict[str, int]
    relationship_types: Dict[str, int]
    average_degree: float
    connected_components: int


class AnalyticsMetrics(BaseModel):
    """分析指标模型"""
    total_entities: int
    total_relationships: int
    entities_by_type: Dict[str, int]
    relationships_by_type: Dict[str, int]
    most_connected_entities: List[Dict[str, Any]]
    recent_additions: int


# ========== 通用响应模型 ==========

class MessageResponse(BaseModel):
    """通用消息响应模型"""
    message: str
    success: bool
    data: Optional[Dict[str, Any]] = None


class ErrorResponse(BaseModel):
    """错误响应模型"""
    error: str
    detail: Optional[str] = None
    error_code: Optional[str] = None