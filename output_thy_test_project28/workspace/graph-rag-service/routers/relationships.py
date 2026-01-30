"""
关系管理路由
提供关系的CRUD操作
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import logging

from database import get_db
from schemas import (
    RelationshipCreate, RelationshipResponse, RelationshipModel,
    BatchRelationshipCreateRequest, BatchRelationshipCreateResponse,
    RelationshipExtractRequest, RelationshipExtractResponse,
    MessageResponse
)
from database import GraphRelationship, GraphEntity
from utils import (
    get_neo4j_driver,
    create_neo4j_relationship
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post('/', response_model=RelationshipResponse, status_code=status.HTTP_201_CREATED)
async def create_relationship(
    relationship: RelationshipCreate,
    db: Session = Depends(get_db)
):
    """
    创建新关系
    
    同时在PostgreSQL和Neo4j中创建关系
    """
    try:
        # 1. 验证源实体和目标实体是否存在
        source_entity = db.query(GraphEntity).filter(
            GraphEntity.id == relationship.source_entity_id,
            GraphEntity.is_active == True
        ).first()
        
        target_entity = db.query(GraphEntity).filter(
            GraphEntity.id == relationship.target_entity_id,
            GraphEntity.is_active == True
        ).first()
        
        if not source_entity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'源实体 ID {relationship.source_entity_id} 不存在'
            )
        
        if not target_entity:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'目标实体 ID {relationship.target_entity_id} 不存在'
            )
        
        # 2. 在PostgreSQL中创建关系记录
        db_relationship = GraphRelationship(
            source_entity_id=relationship.source_entity_id,
            target_entity_id=relationship.target_entity_id,
            relationship_type=relationship.relationship_type,
            properties=relationship.properties,
            confidence=relationship.confidence
        )
        db.add(db_relationship)
        db.commit()
        db.refresh(db_relationship)
        
        # 3. 在Neo4j中创建关系
        try:
            # 获取Neo4j节点ID
            source_neo4j_id = source_entity.properties.get('neo4j_id')
            target_neo4j_id = target_entity.properties.get('neo4j_id')
            
            if source_neo4j_id and target_neo4j_id:
                driver = get_neo4j_driver()
                success = create_neo4j_relationship(
                    driver,
                    source_neo4j_id,
                    target_neo4j_id,
                    relationship.relationship_type,
                    relationship.properties
                )
                
                if success:
                    logger.info(f'关系在Neo4j中创建成功: {source_entity.name} -> {target_entity.name}')
                else:
                    logger.warning(f'关系在Neo4j中创建失败')
            else:
                logger.warning(f'实体缺少Neo4j ID，无法在Neo4j中创建关系')
            
        except Exception as e:
            logger.error(f'在Neo4j中创建关系失败: {e}')
            # 不影响PostgreSQL的创建，继续执行
        
        return db_relationship
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'创建关系失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'创建关系失败: {str(e)}'
        )


@router.get('/', response_model=List[RelationshipResponse])
async def list_relationships(
    skip: int = Query(0, ge=0, description='跳过的记录数'),
    limit: int = Query(10, ge=1, le=100, description='返回的记录数'),
    relationship_type: Optional[str] = Query(None, description='关系类型过滤'),
    entity_id: Optional[int] = Query(None, description='实体ID过滤（作为源或目标）'),
    db: Session = Depends(get_db)
):
    """
    获取关系列表
    
    支持分页、类型过滤和实体过滤
    """
    try:
        query = db.query(GraphRelationship).filter(GraphRelationship.is_active == True)
        
        # 类型过滤
        if relationship_type:
            query = query.filter(GraphRelationship.relationship_type == relationship_type)
        
        # 实体过滤（作为源或目标）
        if entity_id:
            query = query.filter(
                (GraphRelationship.source_entity_id == entity_id) |
                (GraphRelationship.target_entity_id == entity_id)
            )
        
        # 分页
        relationships = query.order_by(GraphRelationship.created_at.desc()).offset(skip).limit(limit).all()
        
        return relationships
        
    except Exception as e:
        logger.error(f'获取关系列表失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取关系列表失败: {str(e)}'
        )


@router.get('/{relationship_id}', response_model=RelationshipResponse)
async def get_relationship(
    relationship_id: int,
    db: Session = Depends(get_db)
):
    """
    获取单个关系详情
    """
    try:
        relationship = db.query(GraphRelationship).filter(
            GraphRelationship.id == relationship_id,
            GraphRelationship.is_active == True
        ).first()
        
        if not relationship:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'关系 ID {relationship_id} 不存在'
            )
        
        return relationship
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取关系详情失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取关系详情失败: {str(e)}'
        )


@router.put('/{relationship_id}', response_model=RelationshipResponse)
async def update_relationship(
    relationship_id: int,
    relationship_update: RelationshipModel,
    db: Session = Depends(get_db)
):
    """
    更新关系信息
    """
    try:
        relationship = db.query(GraphRelationship).filter(
            GraphRelationship.id == relationship_id,
            GraphRelationship.is_active == True
        ).first()
        
        if not relationship:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'关系 ID {relationship_id} 不存在'
            )
        
        # 更新字段
        relationship.relationship_type = relationship_update.relationship_type
        relationship.properties = relationship_update.properties
        relationship.confidence = relationship_update.confidence
        
        db.commit()
        db.refresh(relationship)
        
        logger.info(f'关系 {relationship_id} 更新成功')
        
        return relationship
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'更新关系失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'更新关系失败: {str(e)}'
        )


@router.delete('/{relationship_id}', response_model=MessageResponse)
async def delete_relationship(
    relationship_id: int,
    db: Session = Depends(get_db)
):
    """
    删除关系（软删除）
    """
    try:
        relationship = db.query(GraphRelationship).filter(
            GraphRelationship.id == relationship_id,
            GraphRelationship.is_active == True
        ).first()
        
        if not relationship:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f'关系 ID {relationship_id} 不存在'
            )
        
        # 软删除
        relationship.is_active = False
        
        db.commit()
        
        logger.info(f'关系 {relationship_id} 已删除')
        
        return MessageResponse(
            message='关系删除成功',
            success=True,
            data={'relationship_id': relationship_id}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'删除关系失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'删除关系失败: {str(e)}'
        )


@router.post('/batch', response_model=BatchRelationshipCreateResponse)
async def batch_create_relationships(
    request: BatchRelationshipCreateRequest,
    db: Session = Depends(get_db)
):
    """
    批量创建关系
    
    支持一次性创建多个关系
    """
    created_count = 0
    failed_count = 0
    relationship_ids = []
    
    try:
        driver = get_neo4j_driver()
        
        for rel_data in request.relationships:
            try:
                # 验证实体是否存在
                source_entity = db.query(GraphEntity).filter(
                    GraphEntity.id == rel_data.source_entity_id,
                    GraphEntity.is_active == True
                ).first()
                
                target_entity = db.query(GraphEntity).filter(
                    GraphEntity.id == rel_data.target_entity_id,
                    GraphEntity.is_active == True
                ).first()
                
                if not source_entity or not target_entity:
                    failed_count += 1
                    continue
                
                # 创建数据库记录
                db_relationship = GraphRelationship(
                    source_entity_id=rel_data.source_entity_id,
                    target_entity_id=rel_data.target_entity_id,
                    relationship_type=rel_data.relationship_type,
                    properties=rel_data.properties,
                    confidence=rel_data.confidence
                )
                db.add(db_relationship)
                db.flush()  # 获取ID但不提交
                
                # 在Neo4j中创建关系
                source_neo4j_id = source_entity.properties.get('neo4j_id')
                target_neo4j_id = target_entity.properties.get('neo4j_id')
                
                if source_neo4j_id and target_neo4j_id:
                    create_neo4j_relationship(
                        driver,
                        source_neo4j_id,
                        target_neo4j_id,
                        rel_data.relationship_type,
                        rel_data.properties
                    )
                
                relationship_ids.append(db_relationship.id)
                created_count += 1
                
            except Exception as e:
                logger.error(f'创建关系失败: {e}')
                failed_count += 1
                continue
        
        db.commit()
        
        logger.info(f'批量创建关系完成: 成功 {created_count}, 失败 {failed_count}')
        
        return BatchRelationshipCreateResponse(
            created_count=created_count,
            failed_count=failed_count,
            relationship_ids=relationship_ids
        )
        
    except Exception as e:
        db.rollback()
        logger.error(f'批量创建关系失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'批量创建关系失败: {str(e)}'
        )


@router.get('/types/list')
async def list_relationship_types(db: Session = Depends(get_db)):
    """
    获取所有关系类型列表
    """
    try:
        from sqlalchemy import func
        
        types = db.query(
            GraphRelationship.relationship_type,
            func.count(GraphRelationship.id).label('count')
        ).filter(
            GraphRelationship.is_active == True
        ).group_by(GraphRelationship.relationship_type).all()
        
        result = [
            {'type': t[0], 'count': t[1]}
            for t in types
        ]
        
        return {'relationship_types': result, 'total_types': len(result)}
        
    except Exception as e:
        logger.error(f'获取关系类型失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取关系类型失败: {str(e)}'
        )


@router.get('/entity/{entity_id}/neighbors')
async def get_entity_neighbors(
    entity_id: int,
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    获取实体的所有邻居（通过关系连接）
    """
    try:
        # 查找出入的关系
        outgoing_rels = db.query(GraphRelationship).filter(
            GraphRelationship.source_entity_id == entity_id,
            GraphRelationship.is_active == True
        ).all()
        
        incoming_rels = db.query(GraphRelationship).filter(
            GraphRelationship.target_entity_id == entity_id,
            GraphRelationship.is_active == True
        ).all()
        
        neighbors = []
        
        # 处理出度关系
        for rel in outgoing_rels[:limit]:
            target_entity = db.query(GraphEntity).filter(
                GraphEntity.id == rel.target_entity_id,
                GraphEntity.is_active == True
            ).first()
            
            if target_entity:
                neighbors.append({
                    'entity': {
                        'id': target_entity.id,
                        'name': target_entity.name,
                        'type': target_entity.type
                    },
                    'relationship': {
                        'id': rel.id,
                        'type': rel.relationship_type,
                        'direction': 'outgoing'
                    }
                })
        
        # 处理入度关系
        for rel in incoming_rels[:limit]:
            source_entity = db.query(GraphEntity).filter(
                GraphEntity.id == rel.source_entity_id,
                GraphEntity.is_active == True
            ).first()
            
            if source_entity:
                neighbors.append({
                    'entity': {
                        'id': source_entity.id,
                        'name': source_entity.name,
                        'type': source_entity.type
                    },
                    'relationship': {
                        'id': rel.id,
                        'type': rel.relationship_type,
                        'direction': 'incoming'
                    }
                })
        
        return {
            'entity_id': entity_id,
            'total_neighbors': len(neighbors),
            'neighbors': neighbors[:limit]
        }
        
    except Exception as e:
        logger.error(f'获取实体邻居失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取实体邻居失败: {str(e)}'
        )


@router.post('/extract', response_model=RelationshipExtractResponse)
async def extract_relationships(
    request: RelationshipExtractRequest
):
    """
    从上下文中提取关系
    
    基于规则或LLM提取实体之间的关系
    """
    import time
    start_time = time.time()
    
    try:
        relationships = []
        
        # 简单规则提取：基于关键词匹配
        relationship_keywords = {
            'USES': ['使用', '利用', '采用', '基于'],
            'IMPLEMENTS': ['实现', '包含', '支持'],
            'DEPENDS_ON': ['依赖', '需要', '依赖于'],
            'SOLVES': ['解决', '处理', '应对'],
            'IS_A': ['是', '是一种', '属于'],
            'RELATED_TO': ['相关', '关联', '涉及']
        }
        
        for rel_type, keywords in relationship_keywords.items():
            for keyword in keywords:
                if keyword in request.context:
                    relationships.append(RelationshipModel(
                        source_entity_id=0,  # 临时ID，需要映射
                        target_entity_id=0,
                        relationship_type=rel_type,
                        properties={'context': request.context, 'keyword': keyword},
                        confidence=0.7
                    ))
                    break
        
        extraction_time = int((time.time() - start_time) * 1000)
        
        return RelationshipExtractResponse(
            relationships=relationships,
            extraction_time_ms=extraction_time
        )
        
    except Exception as e:
        logger.error(f'关系提取失败: {e}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'关系提取失败: {str(e)}'
        )