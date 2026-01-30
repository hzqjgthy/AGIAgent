"""
知识库管理API端点
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from loguru import logger
import json

from app.db.database import get_db
from app.models.user import User
from app.models.knowledge import GraphEntity, GraphRelation
from app.api.v1.endpoints.auth import get_current_user
from app.services.graph_rag.neo4j_service import neo4j_service

router = APIRouter()


# ==================== 请求/响应模型 ====================

class GraphEntitySchema(BaseModel):
    """图实体模型"""
    id: int
    name: str
    entity_type: str
    description: Optional[str] = None
    occurrence_count: int = 1
    created_at: str

    class Config:
        from_attributes = True


class GraphRelationSchema(BaseModel):
    """图关系模型"""
    id: int
    source_entity_id: int
    target_entity_id: int
    relation_type: str
    weight: float = 1.0
    created_at: str

    class Config:
        from_attributes = True


class GraphStats(BaseModel):
    """图统计信息"""
    total_entities: int
    total_relations: int
    entity_types: Dict[str, int]
    relation_types: Dict[str, int]


class EntitySearchResult(BaseModel):
    """实体搜索结果"""
    entities: List[GraphEntitySchema]
    total: int
    page: int
    page_size: int


class GraphVisualizationData(BaseModel):
    """图可视化数据"""
    nodes: List[Dict[str, Any]]
    links: List[Dict[str, Any]]
    stats: GraphStats


# ==================== 知识图谱查询接口 ====================

@router.get('/entities', response_model=EntitySearchResult)
async def search_entities(
    keyword: Optional[str] = Query(None, description='搜索关键词'),
    entity_type: Optional[str] = Query(None, description='实体类型过滤'),
    skip: int = Query(0, ge=0, description='跳过数量'),
    limit: int = Query(20, ge=1, le=100, description='返回数量'),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    搜索知识图谱实体
    
    支持关键词搜索和类型过滤
    """
    query = select(GraphEntity)
    
    # 关键词搜索
    if keyword:
        query = query.where(GraphEntity.name.ilike(f'%{keyword}%'))
    
    # 类型过滤
    if entity_type:
        query = query.where(GraphEntity.entity_type == entity_type)
    
    # 获取总数
    count_query = select(func.count(GraphEntity.id))
    if keyword:
        count_query = count_query.where(GraphEntity.name.ilike(f'%{keyword}%'))
    if entity_type:
        count_query = count_query.where(GraphEntity.entity_type == entity_type)
    
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # 分页查询
    query = query.order_by(GraphEntity.occurrence_count.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    entities = result.scalars().all()
    
    return EntitySearchResult(
        entities=list(entities),
        total=total,
        page=skip // limit + 1,
        page_size=limit
    )


@router.get('/entities/{entity_id}', response_model=GraphEntitySchema)
async def get_entity(
    entity_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取实体详情
    """
    result = await db.execute(select(GraphEntity).where(GraphEntity.id == entity_id))
    entity = result.scalar_one_or_none()
    
    if not entity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='实体不存在'
        )
    
    return entity


@router.get('/entities/{entity_id}/relations')
async def get_entity_relations(
    entity_id: int,
    relation_type: Optional[str] = Query(None, description='关系类型过滤'),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取实体的关系
    """
    # 验证实体存在
    entity_result = await db.execute(select(GraphEntity).where(GraphEntity.id == entity_id))
    entity = entity_result.scalar_one_or_none()
    
    if not entity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='实体不存在'
        )
    
    # 查询关系（作为起点或终点）
    query = select(GraphRelation).where(
        (GraphRelation.source_entity_id == entity_id) | 
        (GraphRelation.target_entity_id == entity_id)
    )
    
    if relation_type:
        query = query.where(GraphRelation.relation_type == relation_type)
    
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    relations = result.scalars().all()
    
    # 获取相关实体信息
    related_entities = []
    for relation in relations:
        other_id = relation.target_entity_id if relation.source_entity_id == entity_id else relation.source_entity_id
        other_result = await db.execute(select(GraphEntity).where(GraphEntity.id == other_id))
        other_entity = other_result.scalar_one_or_none()
        
        if other_entity:
            related_entities.append({
                'relation': GraphRelationSchema.model_validate(relation),
                'entity': GraphEntitySchema.model_validate(other_entity),
                'direction': 'outgoing' if relation.source_entity_id == entity_id else 'incoming'
            })
    
    return {
        'entity': GraphEntitySchema.model_validate(entity),
        'relations': related_entities,
        'total': len(related_entities)
    }


@router.get('/stats', response_model=GraphStats)
async def get_knowledge_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取知识图谱统计信息
    """
    # 总实体数
    entity_count_result = await db.execute(select(func.count(GraphEntity.id)))
    total_entities = entity_count_result.scalar() or 0
    
    # 总关系数
    relation_count_result = await db.execute(select(func.count(GraphRelation.id)))
    total_relations = relation_count_result.scalar() or 0
    
    # 按类型分组统计实体
    entity_type_result = await db.execute(
        select(GraphEntity.entity_type, func.count(GraphEntity.id))
        .group_by(GraphEntity.entity_type)
    )
    entity_types = {row[0]: row[1] for row in entity_type_result.fetchall()}
    
    # 按类型分组统计关系
    relation_type_result = await db.execute(
        select(GraphRelation.relation_type, func.count(GraphRelation.id))
        .group_by(GraphRelation.relation_type)
    )
    relation_types = {row[0]: row[1] for row in relation_type_result.fetchall()}
    
    return GraphStats(
        total_entities=total_entities,
        total_relations=total_relations,
        entity_types=entity_types,
        relation_types=relation_types
    )


@router.get('/graph/subgraph')
async def get_subgraph(
    center_entity_id: Optional[int] = Query(None, description='中心实体ID'),
    entity_name: Optional[str] = Query(None, description='中心实体名称'),
    max_hops: int = Query(2, ge=1, le=3, description='最大跳数'),
    max_nodes: int = Query(50, ge=1, le=200, description='最大节点数'),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取子图数据用于可视化
    
    可以通过实体ID或名称指定中心节点
    """
    try:
        # 确定中心实体
        if center_entity_id:
            result = await db.execute(select(GraphEntity).where(GraphEntity.id == center_entity_id))
            center_entity = result.scalar_one_or_none()
        elif entity_name:
            result = await db.execute(
                select(GraphEntity).where(GraphEntity.name.ilike(f'%{entity_name}%'))
            )
            center_entity = result.scalar_one_or_none()
        else:
            # 获取最热门的实体
            result = await db.execute(
                select(GraphEntity)
                .order_by(GraphEntity.occurrence_count.desc())
                .limit(1)
            )
            center_entity = result.scalar_one_or_none()
        
        if not center_entity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='未找到指定的实体'
            )
        
        # 从Neo4j获取子图数据
        entities = [center_entity.name]
        graph_data = await neo4j_service.search_related_context(
            entities=entities,
            max_hops=max_hops,
            max_nodes=max_nodes
        )
        
        # 构建可视化数据
        nodes = []
        links = []
        
        # 添加中心节点
        nodes.append({
            'id': f'entity_{center_entity.id}',
            'name': center_entity.name,
            'type': center_entity.entity_type,
            'description': center_entity.description,
            'size': 20,  # 中心节点较大
            'color': '#ff6b6b',
            'is_center': True
        })
        
        # 添加相关节点和边
        processed_nodes = {center_entity.id}
        
        for node_data in graph_data.get('nodes', []):
            # 查找PostgreSQL中的实体信息
            result = await db.execute(
                select(GraphEntity).where(GraphEntity.name == node_data.get('name'))
            )
            entity = result.scalar_one_or_none()
            
            if entity and entity.id not in processed_nodes:
                nodes.append({
                    'id': f'entity_{entity.id}',
                    'name': entity.name,
                    'type': entity.entity_type,
                    'description': entity.description,
                    'size': 10,
                    'color': '#4ecdc4',
                    'is_center': False
                })
                processed_nodes.add(entity.id)
        
        for rel_data in graph_data.get('relationships', []):
            source_name = rel_data.get('source')
            target_name = rel_data.get('target')
            rel_type = rel_data.get('type')
            
            # 查找实体ID
            source_result = await db.execute(
                select(GraphEntity).where(GraphEntity.name == source_name)
            )
            source_entity = source_result.scalar_one_or_none()
            
            target_result = await db.execute(
                select(GraphEntity).where(GraphEntity.name == target_name)
            )
            target_entity = target_result.scalar_one_or_none()
            
            if source_entity and target_entity:
                links.append({
                    'source': f'entity_{source_entity.id}',
                    'target': f'entity_{target_entity.id}',
                    'type': rel_type,
                    'weight': rel_data.get('weight', 1.0)
                })
        
        # 获取统计信息
        stats_result = await get_knowledge_stats(current_user, db)
        
        return GraphVisualizationData(
            nodes=nodes[:max_nodes],
            links=links,
            stats=stats_result
        )
        
    except Exception as e:
        logger.error(f'❌ 获取子图失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取子图失败: {str(e)}'
        )


@router.post('/entities')
async def create_entity(
    name: str = Field(..., description='实体名称'),
    entity_type: str = Field(..., description='实体类型'),
    description: Optional[str] = Field(None, description='实体描述'),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    手动创建知识图谱实体
    """
    # 检查是否已存在
    result = await db.execute(
        select(GraphEntity).where(GraphEntity.name == name)
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='实体已存在'
        )
    
    # 创建实体
    entity = GraphEntity(
        name=name,
        entity_type=entity_type,
        description=description
    )
    
    db.add(entity)
    await db.commit()
    await db.refresh(entity)
    
    # 同步到Neo4j
    try:
        await neo4j_service.add_entity(
            name=entity.name,
            entity_type=entity.entity_type,
            description=entity.description or ''
        )
        # 更新Neo4j ID
        await db.execute(
            select(GraphEntity).where(GraphEntity.id == entity.id)
        )
    except Exception as e:
        logger.warning(f'同步到Neo4j失败: {str(e)}')
    
    return GraphEntitySchema.model_validate(entity)


@router.delete('/entities/{entity_id}')
async def delete_entity(
    entity_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    删除知识图谱实体
    """
    result = await db.execute(select(GraphEntity).where(GraphEntity.id == entity_id))
    entity = result.scalar_one_or_none()
    
    if not entity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='实体不存在'
        )
    
    # 删除相关关系
    from sqlalchemy import delete
    await db.execute(
        delete(GraphRelation).where(
            (GraphRelation.source_entity_id == entity_id) |
            (GraphRelation.target_entity_id == entity_id)
        )
    )
    
    # 删除实体
    await db.execute(delete(GraphEntity).where(GraphEntity.id == entity_id))
    await db.commit()
    
    return {'message': '实体已删除'}


@router.get('/types')
async def get_entity_types(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取所有实体类型
    """
    result = await db.execute(
        select(GraphEntity.entity_type)
        .distinct()
        .order_by(GraphEntity.entity_type)
    )
    types = [row[0] for row in result.fetchall()]
    
    return {
        'entity_types': types,
        'total': len(types)
    }


@router.post('/extract')
async def extract_entities_from_text(
    text: str = Field(..., description='要提取实体的文本'),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    从文本中提取实体和关系
    """
    try:
        # 使用LLM提取实体
        entities = await neo4j_service.extract_entities(text)
        
        # 提取关系
        if len(entities) > 1:
            graph_data = await neo4j_service.search_related_context(entities, max_hops=1)
        else:
            graph_data = {'nodes': [], 'relationships': []}
        
        return {
            'text': text[:200] + '...' if len(text) > 200 else text,
            'extracted_entities': entities,
            'existing_graph': graph_data
        }
        
    except Exception as e:
        logger.error(f'❌ 实体提取失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'实体提取失败: {str(e)}'
        )