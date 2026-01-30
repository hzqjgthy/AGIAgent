from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
import aiofiles
import httpx

from database import get_db
from models import User, KnowledgeDocument
from schemas import (
    KnowledgeDocumentCreate, 
    KnowledgeDocumentUpdate, 
    KnowledgeDocumentResponse,
    DocumentUploadResponse
)
from utils import get_current_active_user
from config import settings

router = APIRouter()


@router.post('/upload', response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    category: Optional[str] = None,
    tags: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """上传文档到知识库"""
    
    # 验证文件类型
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'不支持的文件类型。支持的类型: {", ".join(settings.ALLOWED_EXTENSIONS)}'
        )
    
    # 创建上传目录
    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)
    
    # 保存文件
    file_path = os.path.join(upload_dir, f'{datetime.utcnow().timestamp()}_{file.filename}')
    
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # 读取文件内容
    content = ''
    try:
        async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
            content = await f.read()
    except UnicodeDecodeError:
        # 如果不是文本文件，在实际应用中应该使用PDF解析器等
        content = f'文件: {file.filename} 的内容（需要使用适当的解析器）'
    
    # 创建文档记录
    tags_list = tags.split(',') if tags else []
    
    document = KnowledgeDocument(
        title=file.filename,
        content=content,
        file_path=file_path,
        file_type=file_ext,
        category=category,
        tags=tags_list,
        created_by=current_user.id
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # 异步处理文档（分块、向量化等）
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                'http://rag-service:8000/api/v1/rag/process',
                json={
                    'document_id': document.id,
                    'content': content,
                    'title': file.filename,
                    'metadata': {
                        'category': category,
                        'tags': tags_list
                    }
                }
            )
            if response.status_code == 200:
                result = response.json()
                document.chunk_count = result.get('chunk_count', 0)
                db.commit()
    except Exception as e:
        print(f'RAG处理失败: {e}')
    
    return DocumentUploadResponse(
        document_id=document.id,
        filename=file.filename,
        chunk_count=document.chunk_count,
        message='文档上传成功'
    )


@router.get('/', response_model=List[KnowledgeDocumentResponse])
async def get_documents(
    skip: int = 0,
    limit: int = 50,
    category: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取知识库文档列表"""
    query = db.query(KnowledgeDocument).filter(KnowledgeDocument.is_active == True)
    
    if category:
        query = query.filter(KnowledgeDocument.category == category)
    
    documents = query.order_by(KnowledgeDocument.created_at.desc()).offset(skip).limit(limit).all()
    
    return documents


@router.get('/{document_id}', response_model=KnowledgeDocumentResponse)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取单个文档详情"""
    document = db.query(KnowledgeDocument).filter(
        KnowledgeDocument.id == document_id,
        KnowledgeDocument.is_active == True
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    return document


@router.put('/{document_id}', response_model=KnowledgeDocumentResponse)
async def update_document(
    document_id: int,
    document_update: KnowledgeDocumentUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """更新文档"""
    document = db.query(KnowledgeDocument).filter(
        KnowledgeDocument.id == document_id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 更新字段
    update_data = document_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(document, field, value)
    
    document.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(document)
    
    return document


@router.delete('/{document_id}')
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除文档"""
    document = db.query(KnowledgeDocument).filter(
        KnowledgeDocument.id == document_id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 软删除
    document.is_active = False
    document.updated_at = datetime.utcnow()
    db.commit()
    
    # 从向量数据库中删除
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            await client.delete(
                f'http://rag-service:8000/api/v1/rag/documents/{document_id}'
            )
    except Exception as e:
        print(f'从向量数据库删除失败: {e}')
    
    return {'message': '文档已删除'}


@router.post('/reindex')
async def reindex_knowledge_base(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """重新索引整个知识库"""
    documents = db.query(KnowledgeDocument).filter(
        KnowledgeDocument.is_active == True
    ).all()
    
    reindexed_count = 0
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        for document in documents:
            try:
                response = await client.post(
                    'http://rag-service:8000/api/v1/rag/process',
                    json={
                        'document_id': document.id,
                        'content': document.content,
                        'title': document.title,
                        'metadata': {
                            'category': document.category,
                            'tags': document.tags
                        }
                    }
                )
                if response.status_code == 200:
                    reindexed_count += 1
            except Exception as e:
                print(f'重新索引文档 {document.id} 失败: {e}')
    
    return {
        'message': '重新索引完成',
        'total_documents': len(documents),
        'reindexed_count': reindexed_count
    }


@router.get('/categories/list')
async def get_categories(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取所有文档分类"""
    categories = db.query(KnowledgeDocument.category).filter(
        KnowledgeDocument.is_active == True,
        KnowledgeDocument.category.isnot(None)
    ).distinct().all()
    
    return {
        'categories': [cat[0] for cat in categories if cat[0]]
    }