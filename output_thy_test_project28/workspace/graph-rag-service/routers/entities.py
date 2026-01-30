"""
实体管理路由
提供实体的CRUD操作
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import logging

from database import get_db
from schemas import (
    EntityCreate, EntityResponse, EntityModel,
    BatchEntityCreateRequest, BatchEntityCreateResponse,
    MessageResponse
)
from database import GraphEntity
from utils import (
    get_neo4j_driver,
    create_neo4j_node,
    search_graph_by_keyword
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post('/', response_model=EntityResponse, status_code=status.HTTP_201_CREATED)
async def create_entity(
    entity: EntityCreate,
    db: Session = Depends(get_db)
):
    """
    创建新实体
    
    同时在PostgreSQL和Neo4j中创建实体
    """
    try:
        # 1. 在PostgreSQL中创建实体记录
        db_entity = GraphEntity(
            name=entity.name,
            type=entity.type,
            description=entity.description,
            properties=entity.properties,
            source_document_id=entity.source_document_id,
            confidence=entity.confidence
        )
        db.add(db_entity)
        db.commit()
        db.refresh(db_entity)
        
        # 2. 在Neo4j中创建节点
        try:
            driver = get_neo4j_driver()
            neo4j_id = create_neo4j_node(
                driver,
                entity.type,
                entity.name,
                entity.properties
            )
            
            if neo4j_id:
                # 更新PostgreSQL中的Neo4j ID
                db_entity.properties['neo4j_id'] = neo4j_id
                db.commit()
                logger.info(f'实体 {entity.name} 在Neo4j中创建成功')
            
        except Exception as e:
            logger.error(f'在Neo4j中创建实体失败: {e}')
            # 不影响PostgreSQL的创建，继续执行
        
        return db_entity
        
    except Exception as e:
        db.rollback()
        logger.error(f'创建实体失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'创建实体失败: {str(e)}'
        )


@router.get('/', response_model=List[EntityResponse])
async def list_entities(
    skip: int = Query(0, ge=0, description='跳过的记录数'),
    limit: int = Query(10, ge=1, le=100, description='返回的记录数'),
    entity_type: Optional[str] = Query(None, description='实体类型过滤'),
    search: Optional[str] = Query(None, description='搜索关键词'),
    db: Session = Depends(get_db)
):
    """
    获取实体列表
    
    支持分页、类型过滤和关键词搜索
    """
    try:
        query = db.query(GraphEntity).filter(GraphEntity.is_active == True)
        
        # 类型过滤
        if entity_type:
            query = query.filter(GraphEntity.type == entity_type)
        
        # 关键词搜索
        if search:
            query = query.filter(GraphEntity.name.contains(search))
        
        # 分页
        entities = query.order_by(GraphEntity.created_at.desc()).offset(skip).limit(limit).all()
        
        return entities
        
    except Exception as e:
        logger.error(f'获取实体列表失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取实体列表失败: {str(e)}'
        )


@router.get('/{entity_id}', response_model=EntityResponse)
async def get_entity(
    entity_id: int,
    db: Session = Depends(get_db)
):
    """
    获取单个实体详情
    """
    try:
        entity = db.query(GraphEntity).filter(
            GraphEntity.id == entity_id,
            GraphEntity.is_active == True
        ).first()
        
        if not entity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'实体 ID {entity_id} 不存在'
            )
        
        return entity
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取实体详情失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取实体详情失败: {str(e)}'
        )


@router.put('/{entity_id}', response_model=EntityResponse)
async def update_entity(
    entity_id: int,
    entity_update: EntityModel,
    db: Session = Depends(get_db)
):
    """
    更新实体信息
    """
    try:
        entity = db.query(GraphEntity).filter(
            GraphEntity.id == entity_id,
            GraphEntity.is_active == True
        ).first()
        
        if not entity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'实体 ID {entity_id} 不存在'
            )
        
        # 更新字段
        entity.name = entity_update.name
        entity.type = entity_update.type
        entity.description = entity_update.description
        entity.properties = entity_update.properties
        entity.confidence = entity_update.confidence
        entity.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(entity)
        
        logger.info(f'实体 {entity_id} 更新成功')
        
        return entity
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'更新实体失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'更新实体失败: {str(e)}'
        )


@router.delete('/{entity_id}', response_model=MessageResponse)
async def delete_entity(
    entity_id: int,
    db: Session = Depends(get_db)
):
    """
    删除实体（软删除）
    """
    try:
        entity = db.query(GraphEntity).filter(
            GraphEntity.id == entity_id,
            GraphEntity.is_active == True
        ).first()
        
        if not entity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'实体 ID {entity_id} 不存在'
            )
        
        # 软删除
        entity.is_active = False
        entity.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f'实体 {entity_id} 已删除')
        
        return MessageResponse(
            message='实体删除成功',
            success=True,
            data={'entity_id': entity_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'删除实体失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'删除实体失败: {str(e)}'
        )


@router.post('/batch', response_model=BatchEntityCreateResponse)
async def batch_create_entities(
    request: BatchEntityCreateRequest,
    db: Session = Depends(get_db)
):
    """
    批量创建实体
    
    支持一次性创建多个实体
    """
    created_count = 0
    failed_count = 0
    entity_ids = []
    
    try:
        driver = get_neo4j_driver()
        
        for entity_data in request.entities:
            try:
                # 创建数据库记录
                db_entity = GraphEntity(
                    name=entity_data.name,
                    type=entity_data.type,
                    description=entity_data.description,
                    properties=entity_data.properties,
                    source_document_id=entity_data.source_document_id or request.source_document_id,
                    confidence=entity_data.confidence
                )
                db.add(db_entity)
                db.flush()  # 获取ID但不提交
                
                # 在Neo4j中创建节点
                neo4j_id = create_neo4j_node(
                    driver,
                    entity_data.type,
                    entity_data.name,
                    entity_data.properties
                )
                
                if neo4j_id:
                    db_entity.properties['neo4j_id'] = neo4j_id
                
                entity_ids.append(db_entity.id)
                created_count += 1
                
            except Exception as e:
                logger.error(f'创建实体 {entity_data.name} 失败: {e}')
                failed_count += 1
                continue
        
        db.commit()
        
        logger.info(f'批量创建实体完成: 成功 {created_count}, 失败 {failed_count}')
        
        return BatchEntityCreateResponse(
            created_count=created_count,
            failed_count=failed_count,
            entity_ids=entity_ids
        )
        
    except Exception as e:
        db.rollback()
        logger.error(f'批量创建实体失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'批量创建实体失败: {str(e)}'
        )


@router.get('/types/list')
async def list_entity_types(db: Session = Depends(get_db)):
    """
    获取所有实体类型列表
    """
    try:
        from sqlalchemy import func
        
        types = db.query(
            GraphEntity.type,
            func.count(GraphEntity.id).label('count')
        ).filter(
            GraphEntity.is_active == True
        ).group_by(GraphEntity.type).all()
        
        result = [
            {'type': t[0], 'count': t[1]}
            for t in types
        ]
        
        return {'entity_types': result, 'total_types': len(result)}
        
    except Exception as e:
        logger.error(f'获取实体类型失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取实体类型失败: {str(e)}'
        )


@router.post('/sync-neo4j/{entity_id}', response_model=MessageResponse)
async def sync_entity_to_neo4j(
    entity_id: int,
    db: Session = Depends(get_db)
):
    """
    将实体同步到Neo4j
    
    如果实体在Neo4j中不存在，则创建；如果存在，则更新
    """
    try:
        entity = db.query(GraphEntity).filter(
            GraphEntity.id == entity_id,
            GraphEntity.is_active == True
        ).first()
        
        if not entity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'实体 ID {entity_id} 不存在'
            )
        
        driver = get_neo4j_driver()
        neo4j_id = create_neo4j_node(
            driver,
            entity.type,
            entity.name,
            entity.properties
        )
        
        if neo4j_id:
            entity.properties['neo4j_id'] = neo4j_id
            entity.updated_at = datetime.utcnow()
            db.commit()
            
            return MessageResponse(
                message='实体同步到Neo4j成功',
                success=True,
                data={'neo4j_id': neo4j_id}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='同步到Neo4j失败'
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'同步实体到Neo4j失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'同步实体到Neo4j失败: {str(e)}'
        )