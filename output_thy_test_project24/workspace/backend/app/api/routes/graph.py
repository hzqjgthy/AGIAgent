"""
知识图谱API路由
"""

from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, List
from pydantic import BaseModel

from app.services.graph.graphrag_service import graphrag_service

router = APIRouter(prefix='/api/graph', tags=['知识图谱'])


class EntityCreate(BaseModel):
    """实体创建模型"""
    name: str
    entity_type: str
    description: str = None
    properties: Dict[str, Any] = None


class RelationCreate(BaseModel):
    """关系创建模型"""
    source_name: str
    target_name: str
    relation_type: str
    properties: Dict[str, Any] = None


@router.post('/entities')
async def create_entity(entity: EntityCreate):
    """创建实体节点"""
    try:
        result = graphrag_service.create_entity(
            name=entity.name,
            entity_type=entity.entity_type,
            description=entity.description,
            properties=entity.properties
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'创建实体失败: {str(e)}')


@router.post('/relations')
async def create_relation(relation: RelationCreate):
    """创建实体关系"""
    try:
        result = graphrag_service.create_relation(
            source_name=relation.source_name,
            target_name=relation.target_name,
            relation_type=relation.relation_type,
            properties=relation.properties
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'创建关系失败: {str(e)}')


@router.post('/build')
async def build_graph(text: str, doc_id: str):
    """从文本构建知识图谱"""
    try:
        result = graphrag_service.build_graph_from_text(text, doc_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'构建图谱失败: {str(e)}')


@router.get('/search/entity/{entity_name}')
async def search_by_entity(entity_name: str, depth: int = 2):
    """基于实体的图检索"""
    try:
        results = graphrag_service.search_by_entity(entity_name, depth)
        return {'entity': entity_name, 'results': results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'检索失败: {str(e)}')


@router.get('/search/semantic')
async def semantic_search(query: str, top_k: int = 5):
    """语义搜索"""
    try:
        results = graphrag_service.semantic_search(query, top_k)
        return {'query': query, 'results': results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'语义搜索失败: {str(e)}')


@router.get('/entities/{entity_name}/neighbors')
async def get_neighbors(entity_name: str, relation_type: str = None):
    """获取实体的邻居节点"""
    try:
        results = graphrag_service.get_entity_neighbors(entity_name, relation_type)
        return {'entity': entity_name, 'neighbors': results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'获取邻居失败: {str(e)}')


@router.get('/stats')
async def get_graph_stats():
    """获取图谱统计信息"""
    try:
        stats = graphrag_service.get_graph_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'获取统计信息失败: {str(e)}')


@router.get('/visualize/{entity_name}')
async def visualize_subgraph(entity_name: str, depth: int = 2):
    """获取子图用于可视化"""
    try:
        graph_data = graphrag_service.visualize_subgraph(entity_name, depth)
        return graph_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'可视化失败: {str(e)}')


@router.delete('/entities/{entity_name}')
async def delete_entity(entity_name: str):
    """删除实体"""
    try:
        success = graphrag_service.delete_entity(entity_name)
        return {'success': success}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'删除实体失败: {str(e)}')


@router.post('/clear')
async def clear_all():
    """清空所有图谱数据"""
    try:
        success = graphrag_service.clear_all()
        return {'success': success}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'清空图谱失败: {str(e)}')