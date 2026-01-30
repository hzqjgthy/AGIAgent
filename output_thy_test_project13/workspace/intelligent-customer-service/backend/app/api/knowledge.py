"""
知识库管理API路由
处理知识库的CRUD操作
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import logging

from app.database.database import get_db
from app.models.models import User, KnowledgeBase, Document
from app.models.schemas import (
    KnowledgeBaseCreate, KnowledgeBaseUpdate, KnowledgeBaseResponse,
    KnowledgeBaseDetailResponse, PaginatedResponse
)
from app.core.security import get_current_active_user, get_current_admin_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/knowledge-bases", tags=["Knowledge Bases"])


@router.post("/", response_model=KnowledgeBaseResponse, status_code=status.HTTP_201_CREATED)
async def create_knowledge_base(
    kb_data: KnowledgeBaseCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    创建知识库
    
    Args:
        kb_data: 知识库创建数据
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        创建的知识库信息
    """
    try:
        # 检查名称是否已存在
        existing_kb = db.query(KnowledgeBase).filter(
            KnowledgeBase.name == kb_data.name
        ).first()
        
        if existing_kb:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="知识库名称已存在"
            )
        
        # 创建知识库
        new_kb = KnowledgeBase(
            name=kb_data.name,
            description=kb_data.description,
            category=kb_data.category,
            owner_id=str(current_user.id),
            is_public=kb_data.is_public,
            status="active"
        )
        
        db.add(new_kb)
        db.commit()
        db.refresh(new_kb)
        
        logger.info(f"知识库创建成功: {new_kb.name} by {current_user.username}")
        return new_kb
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"知识库创建失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="知识库创建失败"
        )


@router.get("/", response_model=PaginatedResponse)
async def list_knowledge_bases(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(10, ge=1, le=100, description="每页数量"),
    category: Optional[str] = Query(None, description="分类筛选"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取知识库列表
    
    Args:
        page: 页码
        page_size: 每页数量
        category: 分类筛选
        search: 搜索关键词
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        知识库分页列表
    """
    try:
        # 构建查询
        query = db.query(KnowledgeBase)
        
        # 只显示公开的知识库或自己创建的知识库
        query = query.filter(
            (KnowledgeBase.is_public == True) | 
            (KnowledgeBase.owner_id == str(current_user.id))
        )
        
        # 分类筛选
        if category:
            query = query.filter(KnowledgeBase.category == category)
        
        # 搜索
        if search:
            query = query.filter(
                KnowledgeBase.name.ilike(f"%{search}%") |
                KnowledgeBase.description.ilike(f"%{search}%")
            )
        
        # 排序
        query = query.order_by(KnowledgeBase.created_at.desc())
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()
        
        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=(total + page_size - 1) // page_size
        )
        
    except Exception as e:
        logger.error(f"知识库列表获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="知识库列表获取失败"
        )


@router.get("/{kb_id}", response_model=KnowledgeBaseDetailResponse)
async def get_knowledge_base(
    kb_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取知识库详情
    
    Args:
        kb_id: 知识库ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        知识库详情
    """
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="知识库不存在"
            )
        
        # 检查权限
        if not kb.is_public and kb.owner_id != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此知识库"
            )
        
        # 获取文档数量
        doc_count = db.query(Document).filter(
            Document.kb_id == kb_id
        ).count()
        
        # 构建详情响应
        kb_detail = KnowledgeBaseDetailResponse(
            **kb.__dict__,
            document_count=doc_count
        )
        
        return kb_detail
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"知识库详情获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="知识库详情获取失败"
        )


@router.put("/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    kb_id: str,
    kb_data: KnowledgeBaseUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    更新知识库
    
    Args:
        kb_id: 知识库ID
        kb_data: 更新数据
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        更新后的知识库信息
    """
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="知识库不存在"
            )
        
        # 检查权限
        if kb.owner_id != str(current_user.id) and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权修改此知识库"
            )
        
        # 更新字段
        update_data = kb_data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(kb, key, value)
        
        kb.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(kb)
        
        logger.info(f"知识库更新成功: {kb.name} by {current_user.username}")
        return kb
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"知识库更新失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="知识库更新失败"
        )


@router.delete("/{kb_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_knowledge_base(
    kb_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    删除知识库
    
    Args:
        kb_id: 知识库ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        删除成功
    """
    try:
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="知识库不存在"
            )
        
        # 检查权限
        if kb.owner_id != str(current_user.id) and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权删除此知识库"
            )
        
        db.delete(kb)
        db.commit()
        
        logger.info(f"知识库删除成功: {kb.name} by {current_user.username}")
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"知识库删除失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="知识库删除失败"
        )


@router.get("/categories/list", response_model=List[str])
async def list_categories(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取所有知识库分类
    
    Args:
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        分类列表
    """
    try:
        categories = db.query(KnowledgeBase.category).distinct().all()
        return [cat[0] for cat in categories if cat[0]]
        
    except Exception as e:
        logger.error(f"分类列表获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="分类列表获取失败"
        )