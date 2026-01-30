"""
知识图谱查询路由
提供图查询、路径查找、上下文获取等功能
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import time
import logging

from database import get_db
from schemas import (
    GraphQueryRequest, GraphQueryResponse, GraphNode, GraphEdge,
    PathFindRequest, PathFindResponse, GraphPath,
    EntityContextRequest, EntityContextResponse,
    KeywordSearchRequest, KeywordSearchResponse,
    EntityExtractRequest, EntityExtractResponse,
    EntityModel
)
from database import (
    GraphEntity, GraphRelationship, GraphQueryLog, EntityExtractionCache
from utils import (
    get_neo4j_driver,
    extract_entities_simple,
    extract_entities_nlp,
    extract_entities_llm,
    find_related_entities,
    find_path_between_entities,
    search_graph_by_keyword,
    get_entity_context,
    format_graph_results,
    compute_text_hash
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post('/query', response_model=GraphQueryResponse)
async def query_graph(
    request: GraphQueryRequest,
    db: Session = Depends(get_db)
):
    """
    查询知识图谱
    
    基于用户查询文本，提取实体并查找相关联的知识
    """
    start_time = time.time()
    
    try:
        # 1. 提取查询中的实体
        extracted_entities = []
        if request.method == 'simple':
            entities_data = extract_entities_simple(request.query)
        elif request.method == 'nlp':
            entities_data = extract_entities_nlp(request.query)
        else:
            entities_data = extract_entities_llm(request.query)
        
        # 过滤低置信度实体
        for ent in entities_data:
            if ent['confidence'] >= request.min_confidence:
                extracted_entities.append(ent['name'])
        
        if not extracted_entities:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='未找到相关实体'
            )
        
        # 2. 获取Neo4j驱动
        driver = get_neo4j_driver()
        
        # 3. 对每个实体进行图遍历
        all_nodes = {}
        all_edges = []
        
        for entity_name in extracted_entities[:3]:  # 限制前3个实体
            related_entities = find_related_entities(
                driver,
                entity_name,
                max_depth=request.max_depth,
                limit=request.limit
            )
            
            # 添加节点
            for entity in related_entities:
                node_id = entity['id']
                if node_id not in all_nodes:
                    all_nodes[node_id] = GraphNode(
                        id=node_id,
                        name=entity['name'],
                        labels=entity['labels'],
                        properties=entity['properties'] if request.include_properties else {},
                        distance=entity.get('distance', 0)
                    )
        
        # 4. 构建响应
        nodes = list(all_nodes.values())
        
        # 计算耗时
        search_time = int((time.time() - start_time) * 1000)
        
        # 5. 记录查询日志
        log_entry = GraphQueryLog(
            query=request.query,
            extracted_entities=extracted_entities,
            nodes_found=len(nodes),
            relationships_found=len(all_edges),
            search_time_ms=search_time
        )
        db.add(log_entry)
        db.commit()
        
        return GraphQueryResponse(
            query=request.query,
            nodes=nodes,
            edges=all_edges,
            total_nodes=len(nodes),
            total_edges=len(all_edges),
            search_time_ms=search_time,
            extracted_entities=extracted_entities
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'图查询失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'图查询失败: {str(e)}'
        )


@router.post('/path', response_model=PathFindResponse)
async def find_path(
    request: PathFindRequest
):
    """
    查找两个实体之间的路径
    
    使用图算法查找最短路径或所有路径
    """
    start_time = time.time()
    
    try:
        driver = get_neo4j_driver()
        
        # 查找路径
        paths_data = find_path_between_entities(
            driver,
            request.entity1,
            request.entity2,
            max_length=request.max_length
        )
        
        if not paths_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'未找到 {request.entity1} 和 {request.entity2} 之间的路径'
            )
        
        # 格式化路径
        paths = []
        for path_data in paths_data:
            nodes = [GraphPathNode(name=n, type='ENTITY') for n in path_data['nodes']]
            relationships = [GraphPathEdge(type=r) for r in path_data['relationships']]
            
            paths.append(GraphPath(
                nodes=nodes,
                relationships=relationships,
                length=path_data['length']
            ))
        
        search_time = int((time.time() - start_time) * 1000)
        
        return PathFindResponse(
            entity1=request.entity1,
            entity2=request.entity2,
            paths=paths,
            total_paths=len(paths),
            search_time_ms=search_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'路径查找失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'路径查找失败: {str(e)}'
        )


@router.post('/context', response_model=EntityContextResponse)
async def get_entity_context_endpoint(
    request: EntityContextRequest
):
    """
    获取实体的上下文信息
    
    返回实体的属性和邻居关系
    """
    try:
        driver = get_neo4j_driver()
        
        context_data = get_entity_context(
            driver,
            request.entity_name,
            context_size=request.context_size
        )
        
        if not context_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'未找到实体: {request.entity_name}'
            )
        
        # 格式化邻居信息
        neighbors = []
        for neighbor_data in context_data.get('neighbors', []):
            neighbors.append(NeighborInfo(
                entity=neighbor_data['entity'],
                type=neighbor_data['type'],
                direction=neighbor_data['direction']
            ))
        
        return EntityContextResponse(
            entity_name=context_data['name'],
            labels=context_data['labels'],
            properties=context_data['properties'],
            neighbors=neighbors,
            total_neighbors=len(neighbors)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取实体上下文失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取实体上下文失败: {str(e)}'
        )


@router.post('/search', response_model=KeywordSearchResponse)
async def search_by_keyword(
    request: KeywordSearchRequest
):
    """
    通过关键词搜索实体
    
    支持按实体类型过滤
    """
    start_time = time.time()
    
    try:
        driver = get_neo4j_driver()
        
        results = search_graph_by_keyword(
            driver,
            request.keyword,
            entity_type=request.entity_type,
            limit=request.limit
        )
        
        # 转换为EntityModel
        entities = []
        for entity_data in results:
            entities.append(EntityModel(
                name=entity_data['name'],
                type=entity_data['labels'][0] if entity_data['labels'] else 'UNKNOWN',
                properties=entity_data['properties'],
                confidence=1.0
            ))
        
        search_time = int((time.time() - start_time) * 1000)
        
        return KeywordSearchResponse(
            keyword=request.keyword,
            results=entities,
            total_results=len(entities),
            search_time_ms=search_time
        )
        
    except Exception as e:
        logger.error(f'关键词搜索失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'关键词搜索失败: {str(e)}'
        )


@router.post('/extract-entities', response_model=EntityExtractResponse)
async def extract_entities_from_text(
    request: EntityExtractRequest,
    db: Session = Depends(get_db)
):
    """
    从文本中提取实体
    
    支持多种提取方法：simple, nlp, llm
    """
    start_time = time.time()
    
    try:
        # 检查缓存
        text_hash = compute_text_hash(request.text)
        cache_entry = db.query(EntityExtractionCache).filter(
            EntityExtractionCache.text_hash == text_hash
        ).first()
        
        if cache_entry:
            logger.info('使用缓存的实体提取结果')
            entities_data = cache_entry.entities
        else:
            # 执行实体提取
            if request.method == 'simple':
                entities_data = extract_entities_simple(request.text)
            elif request.method == 'nlp':
                entities_data = extract_entities_nlp(request.text)
            else:
                entities_data = extract_entities_llm(request.text)
            
            # 保存到缓存
            cache_entry = EntityExtractionCache(
                text_hash=text_hash,
                entities=entities_data,
                model_name=request.method
            )
            db.add(cache_entry)
            db.commit()
        
        # 过滤低置信度实体并转换为EntityModel
        entities = []
        for ent_data in entities_data:
            if ent_data['confidence'] >= request.min_confidence:
                entities.append(EntityModel(
                    name=ent_data['name'],
                    type=ent_data['type'],
                    confidence=ent_data['confidence'],
                    properties={'start': ent_data.get('start'), 'end': ent_data.get('end')}
                ))
        
        extraction_time = int((time.time() - start_time) * 1000)
        
        return EntityExtractResponse(
            entities=entities,
            extraction_time_ms=extraction_time,
            method_used=request.method
        )
        
    except Exception as e:
        logger.error(f'实体提取失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'实体提取失败: {str(e)}'
        )


@router.get('/statistics')
async def get_graph_statistics(db: Session = Depends(get_db)):
    """
    获取知识图谱统计信息
    
    返回节点数量、边数量、类型分布等统计信息
    """
    try:
        # 统计实体数量
        total_entities = db.query(GraphEntity).filter(
            GraphEntity.is_active == True
        ).count()
        
        # 统计关系数量
        total_relationships = db.query(GraphRelationship).filter(
            GraphRelationship.is_active == True
        ).count()
        
        # 按类型统计实体
        entities_by_type = {}
        entity_types = db.query(
            GraphEntity.type,
            db.func.count(GraphEntity.id)
        ).filter(
            GraphEntity.is_active == True
        ).group_by(GraphEntity.type).all()
        
        for ent_type, count in entity_types:
            entities_by_type[ent_type] = count
        
        # 按类型统计关系
        relationships_by_type = {}
        rel_types = db.query(
            GraphRelationship.relationship_type,
            db.func.count(GraphRelationship.id)
        ).filter(
            GraphRelationship.is_active == True
        ).group_by(GraphRelationship.relationship_type).all()
        
        for rel_type, count in rel_types:
            relationships_by_type[rel_type] = count
        
        # 最近添加的数量
        from datetime import datetime, timedelta
        recent_date = datetime.utcnow() - timedelta(days=7)
        recent_entities = db.query(GraphEntity).filter(
            GraphEntity.created_at >= recent_date
        ).count()
        
        return {
            'total_entities': total_entities,
            'total_relationships': total_relationships,
            'entities_by_type': entities_by_type,
            'relationships_by_type': relationships_by_type,
            'recent_additions': recent_entities,
            'average_degree': round(total_relationships * 2 / total_entities, 2) if total_entities > 0 else 0
        }
        
    except Exception as e:
        logger.error(f'获取统计信息失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取统计信息失败: {str(e)}'
        )


# 修复：添加缺失的模型定义
class GraphPathNode(BaseModel):
    name: str
    type: str

class GraphPathEdge(BaseModel):
    type: str

class NeighborInfo(BaseModel):
    entity: str
    type: str
    direction: str

# 从schemas导入或重新定义必要的响应模型
from pydantic import BaseModel

class GraphPath(BaseModel):
    nodes: List[GraphPathNode]
    relationships: List[GraphPathEdge]
    length: int

class EntityModel(BaseModel):
    name: str
    type: str
    description: str = None
    properties: dict = {}
    confidence: float = 1.0