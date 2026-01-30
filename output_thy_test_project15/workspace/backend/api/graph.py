'''
知识图谱API路由
'''
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from loguru import logger

from database import get_db
from models import User, KnowledgeBase
from schemas import GraphSearchRequest, GraphData, GraphEntity, GraphRelation, GraphStatistics
from api.auth import get_current_active_user

router = APIRouter()

# 获取全局服务实例
graphrag_service = None

async def get_service():
    '''获取服务实例'''
    global graphrag_service
    if graphrag_service is None:
        from main import graphrag_service as graph
        graphrag_service = graph
    return graphrag_service

@router.post('/search', response_model=GraphData)
async def search_graph(
    request: GraphSearchRequest,
    current_user: User = Depends(get_current_active_user)
):
    '''搜索知识图谱'''
    try:
        graph = await get_service()
        results = await graph.graph_search(request.query, request.max_depth)
        
        if not results:
            return GraphData(nodes=[], relationships=[])
        
        # 合并所有结果
        all_nodes = []
        all_relationships = []
        seen_nodes = set()
        seen_relations = set()
        
        for result in results:
            for node in result.get('nodes', []):
                node_key = f"{node['name']}_{node['type']}"
                if node_key not in seen_nodes:
                    all_nodes.append(GraphEntity(**node))
                    seen_nodes.add(node_key)
            
            for rel in result.get('relationships', []):
                rel_key = f"{rel['source']}_{rel['type']}_{rel['target']}"
                if rel_key not in seen_relations:
                    all_relationships.append(GraphRelation(**rel))
                    seen_relations.add(rel_key)
        
        logger.info(f'图谱搜索完成: {len(all_nodes)} 个节点, {len(all_relationships)} 个关系')
        return GraphData(nodes=all_nodes, relationships=all_relationships)
        
    except Exception as e:
        logger.error(f'图谱搜索失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'图谱搜索失败: {str(e)}'
        )

@router.get('/statistics', response_model=GraphStatistics)
async def get_graph_statistics(
    current_user: User = Depends(get_current_active_user)
):
    '''获取知识图谱统计信息'''
    try:
        graph = await get_service()
        stats = await graph.get_graph_statistics()
        
        return GraphStatistics(
            total_entities=stats.get('total_entities', 0),
            total_relations=stats.get('total_relations', 0),
            entity_types=stats.get('entity_types', []),
            relation_types=stats.get('relation_types', [])
        )
        
    except Exception as e:
        logger.error(f'获取图谱统计失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取图谱统计失败: {str(e)}'
        )

@router.get('/entity/{entity_name}')
async def get_entity_details(
    entity_name: str,
    current_user: User = Depends(get_current_active_user)
):
    '''获取实体详情和上下文'''
    try:
        graph = await get_service()
        context = await graph.get_entity_context(entity_name)
        
        if not context:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='实体不存在'
            )
        
        return {'entity_name': entity_name, 'context': context}
        
    except Exception as e:
        logger.error(f'获取实体详情失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取实体详情失败: {str(e)}'
        )