from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
from app.services.graphrag.graphrag_service import graphrag_service
from loguru import logger

router = APIRouter()

class GraphRequest(BaseModel):
    text: str
    auto_build: bool = True

class EntityRequest(BaseModel):
    name: str
    type: str
    description: str = ''

class RelationRequest(BaseModel):
    source: str
    target: str
    relation_type: str

@router.post('/build')
async def build_graph(request: GraphRequest):
    '''从文本构建知识图谱'''
    try:
        result = graphrag_service.build_graph(request.text)
        return {
            'status': 'success',
            'entities_created': result.get('entities', 0),
            'message': '知识图谱构建成功'
        }
    except Exception as e:
        logger.error(f'构建图谱失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/entities')
async def create_entity(request: EntityRequest):
    '''创建实体'''
    try:
        entity_id = graphrag_service.create_entity(request.name, request.type, request.description)
        if entity_id:
            return {'status': 'success', 'entity_id': entity_id}
        else:
            raise HTTPException(status_code=500, detail='创建实体失败')
    except Exception as e:
        logger.error(f'创建实体失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/relations')
async def create_relation(request: RelationRequest):
    '''创建关系'''
    try:
        success = graphrag_service.create_relation(request.source, request.target, request.relation_type)
        if success:
            return {'status': 'success', 'message': '关系创建成功'}
        else:
            raise HTTPException(status_code=500, detail='创建关系失败')
    except Exception as e:
        logger.error(f'创建关系失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/stats')
async def get_graph_stats():
    '''获取图谱统计信息'''
    try:
        stats = graphrag_service.get_stats()
        return {
            'total_entities': stats.get('e', 0),
            'total_relations': 0
        }
    except Exception as e:
        logger.error(f'获取统计失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/query')
async def query_graph(query: str):
    '''查询知识图谱'''
    try:
        result = graphrag_service.search_graph(query)
        return result
    except Exception as e:
        logger.error(f'查询图谱失败: {e}')
        raise HTTPException(status_code=500, detail=str(e))
