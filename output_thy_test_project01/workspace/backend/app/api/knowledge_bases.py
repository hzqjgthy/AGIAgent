from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from app.core.database import get_db
from app.models.document import KnowledgeBase
from app.models.user import User
from app.api.auth import get_current_user
from app.services.graph.graph_rag import graph_rag_service

router = APIRouter()

class KnowledgeBaseCreate(BaseModel):
    name: str
    description: Optional[str] = None
    is_public: bool = False

class KnowledgeBaseResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    is_public: bool
    created_at: datetime
    document_count: int = 0

class KnowledgeBaseStats(BaseModel):
    total_documents: int
    total_entities: int
    total_relationships: int

@router.post('/', response_model=KnowledgeBaseResponse)
async def create_knowledge_base(
    kb_data: KnowledgeBaseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """创建知识库"""
    # 检查名称是否重复
    existing = db.query(KnowledgeBase).filter(
        KnowledgeBase.name == kb_data.name,
        KnowledgeBase.owner_id == current_user.id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='知识库名称已存在'
        )
    
    kb = KnowledgeBase(
        name=kb_data.name,
        description=kb_data.description,
        owner_id=current_user.id,
        is_public=1 if kb_data.is_public else 0
    )
    
    db.add(kb)
    db.commit()
    db.refresh(kb)
    
    return kb

@router.get('/', response_model=List[KnowledgeBaseResponse])
async def list_knowledge_bases(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取知识库列表"""
    kbs = db.query(KnowledgeBase).filter(
        (KnowledgeBase.owner_id == current_user.id) | (KnowledgeBase.is_public == 1)
    ).offset(skip).limit(limit).all()
    
    # 添加文档计数
    result = []
    for kb in kbs:
        kb_dict = {
            'id': kb.id,
            'name': kb.name,
            'description': kb.description,
            'is_public': kb.is_public == 1,
            'created_at': kb.created_at,
            'document_count': len(kb.documents)
        }
        result.append(KnowledgeBaseResponse(**kb_dict))
    
    return result

@router.get('/{kb_id}', response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取知识库详情"""
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
    
    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='知识库不存在'
        )
    
    # 检查权限
    if kb.owner_id != current_user.id and not kb.is_public:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权限访问此知识库'
        )
    
    return {
        'id': kb.id,
        'name': kb.name,
        'description': kb.description,
        'is_public': kb.is_public == 1,
        'created_at': kb.created_at,
        'document_count': len(kb.documents)
    }

@router.get('/{kb_id}/stats', response_model=KnowledgeBaseStats)
async def get_knowledge_base_stats(
    kb_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取知识库统计信息"""
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
    
    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='知识库不存在'
        )
    
    # 获取图谱统计
    graph_stats = graph_rag_service.get_graph_statistics(kb_id)
    
    return {
        'total_documents': len(kb.documents),
        'total_entities': graph_stats.get('entity_count', 0),
        'total_relationships': graph_stats.get('relationship_count', 0)
    }

@router.delete('/{kb_id}')
async def delete_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除知识库"""
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
    
    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='知识库不存在'
        )
    
    if kb.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权限删除此知识库'
        )
    
    # 删除向量数据库中的集合
    try:
        await rag_retriever.delete_collection(f'kb_{kb_id}')
    except Exception as e:
        pass
    
    db.delete(kb)
    db.commit()
    
    return {'message': '知识库已删除'}