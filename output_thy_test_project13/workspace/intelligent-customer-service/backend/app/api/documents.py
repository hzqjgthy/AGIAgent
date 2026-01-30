"""
文档管理API路由
处理文档上传、删除、搜索等操作
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
import logging
from pathlib import Path

from app.database.database import get_db
from app.models.models import User, KnowledgeBase, Document, DocumentChunk
from app.models.schemas import (
    DocumentResponse, DocumentUploadResponse,
    PaginatedResponse, RAGQueryRequest, RAGQueryResponse
)
from app.core.security import get_current_active_user
from app.core.config import settings
from app.services.document_processor import DocumentProcessor

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/documents", tags=["Documents"])

# 文档处理器实例
doc_processor = DocumentProcessor()


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    kb_id: str,
    file: UploadFile = File(...),
    title: Optional[str] = None,
    description: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    上传文档到知识库
    
    Args:
        kb_id: 知识库ID
        file: 上传的文件
        title: 文档标题
        description: 文档描述
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        上传的文档信息
    """
    try:
        # 验证知识库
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
                detail="无权上传到此知识库"
            )
        
        # 验证文件类型
        allowed_extensions = {'.pdf', '.docx', '.doc', '.txt', '.md', '.html', '.json'}
        file_ext = Path(file.filename).suffix.lower()
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的文件类型。支持的类型: {', '.join(allowed_extensions)}"
            )
        
        # 创建上传目录
        upload_dir = Path(settings.UPLOAD_DIR) / kb_id
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存文件
        file_path = upload_dir / f"{datetime.utcnow().timestamp()}_{file.filename}"
        
        with open(file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # 处理文档
        process_result = await doc_processor.process_document(
            file_path=str(file_path),
            file_type=file_ext,
            title=title or file.filename,
            description=description
        )
        
        # 创建文档记录
        new_doc = Document(
            kb_id=kb_id,
            title=process_result['title'],
            content=process_result['content'],
            file_path=str(file_path),
            file_type=file_ext,
            file_size=len(content),
            chunk_count=process_result['chunk_count'],
            status="indexed",
            uploaded_by=str(current_user.id)
        )
        
        db.add(new_doc)
        db.commit()
        db.refresh(new_doc)
        
        # 索引文档（异步）
        try:
            from app.main import app
            if hasattr(app.state, 'rag_engine'):
                await app.state.rag_engine.index_document(new_doc, db)
        except Exception as e:
            logger.error(f"文档索引失败: {str(e)}", exc_info=True)
        
        logger.info(f"文档上传成功: {new_doc.title} to KB {kb_name}")
        return DocumentUploadResponse(
            document=new_doc,
            chunks_created=process_result['chunk_count'],
            message="文档上传并索引成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"文档上传失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文档上传失败: {str(e)}"
        )


@router.get("/", response_model=PaginatedResponse)
async def list_documents(
    kb_id: Optional[str] = Query(None, description="知识库ID"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取文档列表
    
    Args:
        kb_id: 知识库ID
        page: 页码
        page_size: 每页数量
        search: 搜索关键词
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        文档分页列表
    """
    try:
        # 构建查询
        query = db.query(Document)
        
        # 知识库筛选
        if kb_id:
            query = query.filter(Document.kb_id == kb_id)
        
        # 搜索
        if search:
            query = query.filter(
                Document.title.ilike(f"%{search}%") |
                Document.content.ilike(f"%{search}%")
            )
        
        # 排序
        query = query.order_by(Document.created_at.desc())
        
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
        logger.error(f"文档列表获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="文档列表获取失败"
        )


@router.get("/{doc_id}", response_model=DocumentResponse)
async def get_document(
    doc_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取文档详情
    
    Args:
        doc_id: 文档ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        文档详情
    """
    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        # 检查权限
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == doc.kb_id).first()
        if not kb.is_public and kb.owner_id != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此文档"
            )
        
        return doc
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文档详情获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="文档详情获取失败"
        )


@router.delete("/{doc_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    doc_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    删除文档
    
    Args:
        doc_id: 文档ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        删除成功
    """
    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        # 检查权限
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == doc.kb_id).first()
        if kb.owner_id != str(current_user.id) and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权删除此文档"
            )
        
        # 删除文件
        if doc.file_path and os.path.exists(doc.file_path):
            os.remove(doc.file_path)
        
        # 删除数据库记录（级联删除chunks）
        db.delete(doc)
        db.commit()
        
        # 从向量数据库删除（异步）
        try:
            from app.main import app
            if hasattr(app.state, 'rag_engine'):
                await app.state.rag_engine.delete_document(doc_id)
        except Exception as e:
            logger.error(f"向量数据库删除失败: {str(e)}", exc_info=True)
        
        logger.info(f"文档删除成功: {doc.title} by {current_user.username}")
        return None
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"文档删除失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="文档删除失败"
        )


@router.get("/{doc_id}/chunks", response_model=List[DocumentChunk])
async def get_document_chunks(
    doc_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取文档的分块列表
    
    Args:
        doc_id: 文档ID
        page: 页码
        page_size: 每页数量
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        文档分块列表
    """
    try:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        # 检查权限
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == doc.kb_id).first()
        if not kb.is_public and kb.owner_id != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此文档"
            )
        
        # 获取分块
        offset = (page - 1) * page_size
        chunks = db.query(DocumentChunk).filter(
            DocumentChunk.doc_id == doc_id
        ).order_by(DocumentChunk.chunk_index).offset(offset).limit(page_size).all()
        
        return chunks
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文档分块获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="文档分块获取失败"
        )