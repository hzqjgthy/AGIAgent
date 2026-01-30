"""
文档管理API端点
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from typing import List, Optional
from pathlib import Path
import shutil
import uuid
from datetime import datetime

from app.db.database import get_db
from app.models.user import User
from app.models.document import Document, DocumentChunk
from app.schemas.document import Document as DocumentSchema, DocumentCreate, DocumentUpdate
from app.api.v1.endpoints.auth import get_current_user
from app.services.rag.rag_service import rag_service
from app.core.config import settings

router = APIRouter()


@router.post('/upload', response_model=DocumentSchema, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = None,
    description: Optional[str] = None,
    tags: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """上传文档"""
    # 验证文件类型
    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in [f'.{ext}' for ext in settings.ALLOWED_EXTENSIONS]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'不支持的文件类型。支持的类型: {", ".join(settings.ALLOWED_EXTENSIONS)}'
        )
    
    # 验证文件大小
    file_content = await file.read()
    if len(file_content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'文件大小超过限制 ({settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB)'
        )
    
    # 保存文件
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(exist_ok=True)
    
    file_id = str(uuid.uuid4())
    filename = f'{file_id}_{file.filename}'
    file_path = upload_dir / filename
    
    with open(file_path, 'wb') as f:
        f.write(file_content)
    
    # 创建文档记录
    document = Document(
        title=title or file.filename,
        filename=file.filename,
        file_path=str(file_path),
        file_size=len(file_content),
        file_type=file_extension[1:],
        mime_type=file.content_type,
        status='uploading',
        uploaded_by=current_user.id,
        metadata=f'{{"description": "{description or ""}", "tags": "{tags or ""}"}}',
        tags=tags
    )
    
    db.add(document)
    await db.commit()
    await db.refresh(document)
    
    # 异步处理文档（添加到RAG系统）
    try:
        # 更新状态为处理中
        await db.execute(
            update(Document).where(Document.id == document.id).values(status='processing')
        )
        await db.commit()
        
        # 添加到RAG系统
        await rag_service.add_document_to_rag(str(file_path), document.id)
        
        # 更新状态为就绪
        await db.execute(
            update(Document)
            .where(Document.id == document.id)
            .values(
                status='ready',
                indexed_at=datetime.utcnow()
            )
        )
        await db.commit()
        await db.refresh(document)
        
    except Exception as e:
        await db.execute(
            update(Document)
            .where(Document.id == document.id)
            .values(status='error', error_message=str(e))
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'文档处理失败: {str(e)}'
        )
    
    return document


@router.get('/', response_model=List[DocumentSchema])
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """获取文档列表"""
    query = select(Document)
    
    if status_filter:
        query = query.where(Document.status == status_filter)
    
    # 普通用户只能看到自己上传的文档
    if not current_user.is_superuser:
        query = query.where(Document.uploaded_by == current_user.id)
    
    query = query.order_by(Document.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    documents = result.scalars().all()
    
    return list(documents)


@router.get('/{document_id}', response_model=DocumentSchema)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """获取文档详情"""
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 权限检查
    if document.uploaded_by != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权访问此文档'
        )
    
    return document


@router.put('/{document_id}', response_model=DocumentSchema)
async def update_document(
    document_id: int,
    document_update: DocumentUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """更新文档信息"""
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 权限检查
    if document.uploaded_by != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权修改此文档'
        )
    
    # 更新字段
    update_data = document_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(document, field, value)
    
    await db.commit()
    await db.refresh(document)
    
    return document


@router.delete('/{document_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """删除文档"""
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 权限检查
    if document.uploaded_by != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权删除此文档'
        )
    
    # 删除文件
    try:
        file_path = Path(document.file_path)
        if file_path.exists():
            file_path.unlink()
    except Exception as e:
        print(f'删除文件失败: {str(e)}')
    
    # 删除数据库记录
    await db.execute(delete(Document).where(Document.id == document_id))
    await db.commit()
    
    return None


@router.get('/{document_id}/chunks', response_model=List[DocumentChunk])
async def get_document_chunks(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """获取文档的分块"""
    result = await db.execute(select(Document).where(Document.id == document_id))
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 权限检查
    if document.uploaded_by != current_user.id and not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权访问此文档'
        )
    
    result = await db.execute(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
    )
    chunks = result.scalars().all()
    
    return list(chunks)