from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from app.models.database import get_db
from app.models.models import Document, KnowledgeBase
from app.services.rag.rag_service import rag_service
from app.services.graphrag.graph_service import graph_service
from app.core.config import settings
from loguru import logger
import os
import aiofiles
from pathlib import Path
from datetime import datetime
import uuid

router = APIRouter(prefix='/documents', tags=['文档管理'])


class DocumentResponse(BaseModel):
    id: int
    filename: str
    original_filename: str
    file_size: int
    status: str
    chunk_count: int
    created_at: str


class ProcessDocumentRequest(BaseModel):
    document_id: int
    create_vector_store: bool = True
    create_graph: bool = True
    collection_name: str = 'default'


@router.post('/upload', response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    user_id: int = 1,
    db: Session = Depends(get_db)
):
    """上传文档"""
    try:
        # 验证文件类型
        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f'不支持的文件类型。允许的类型: {settings.ALLOWED_EXTENSIONS}'
            )
        
        # 创建上传目录
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成唯一文件名
        unique_filename = f'{uuid.uuid4()}{file_extension}'
        file_path = upload_dir / unique_filename
        
        # 保存文件
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        file_size = len(content)
        
        # 检查文件大小
        if file_size > settings.MAX_FILE_SIZE:
            os.remove(file_path)
            raise HTTPException(
                status_code=400,
                detail=f'文件大小超过限制 ({settings.MAX_FILE_SIZE / 1024 / 1024}MB)'
            )
        
        # 保存文档记录
        document = Document(
            filename=unique_filename,
            original_filename=file.filename,
            file_path=str(file_path),
            file_size=file_size,
            mime_type=file.content_type,
            uploaded_by=user_id
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        logger.info(f'文档上传成功: {file.filename}')
        
        return DocumentResponse(
            id=document.id,
            filename=document.filename,
            original_filename=document.original_filename,
            file_size=document.file_size,
            status=document.status,
            chunk_count=document.chunk_count,
            created_at=document.created_at.isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'文档上传失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))


@router.post('/process')
async def process_document(
    request: ProcessDocumentRequest,
    db: Session = Depends(get_db)
):
    """处理文档：加载、分块、向量化、构建图谱"""
    try:
        # 获取文档
        document = db.query(Document).filter(Document.id == request.document_id).first()
        if not document:
            raise HTTPException(status_code=404, detail='文档不存在')
        
        # 更新状态为处理中
        document.status = 'processing'
        db.commit()
        
        # 1. 加载文档
        documents = rag_service.load_document(document.file_path)
        
        # 2. 分割文档
        chunks = rag_service.split_documents(documents)
        document.chunk_count = len(chunks)
        
        # 3. 创建向量存储
        if request.create_vector_store:
            rag_service.create_vector_store(chunks, request.collection_name)
            logger.info(f'向量存储创建成功: {request.collection_name}')
        
        # 4. 构建知识图谱
        if request.create_graph:
            for chunk in chunks:
                graph_service.build_graph_from_text(chunk.page_content)
            logger.info('知识图谱构建成功')
        
        # 更新状态为完成
        document.status = 'completed'
        db.commit()
        
        return {
            'message': '文档处理完成',
            'document_id': document.id,
            'chunk_count': document.chunk_count,
            'collection_name': request.collection_name
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'文档处理失败: {str(e)}')
        # 更新状态为失败
        if document:
            document.status = 'failed'
            db.commit()
        raise HTTPException(status_code=500, detail=str(e))


@router.get('/list', response_model=List[DocumentResponse])
async def list_documents(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """获取文档列表"""
    try:
        documents = db.query(Document).order_by(
            Document.created_at.desc()
        ).offset(skip).limit(limit).all()
        
        return [
            DocumentResponse(
                id=doc.id,
                filename=doc.filename,
                original_filename=doc.original_filename,
                file_size=doc.file_size,
                status=doc.status,
                chunk_count=doc.chunk_count,
                created_at=doc.created_at.isoformat()
            )
            for doc in documents
        ]
    except Exception as e:
        logger.error(f'获取文档列表失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))


@router.delete('/{document_id}')
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """删除文档"""
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            raise HTTPException(status_code=404, detail='文档不存在')
        
        # 删除文件
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
        
        # 删除数据库记录
        db.delete(document)
        db.commit()
        
        logger.info(f'文档已删除: {document.original_filename}')
        return {'message': '文档已删除'}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'删除文档失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))


@router.get('/stats')
async def get_document_stats(db: Session = Depends(get_db)):
    """获取文档统计信息"""
    try:
        total_documents = db.query(Document).count()
        completed_documents = db.query(Document).filter(
            Document.status == 'completed'
        ).count()
        processing_documents = db.query(Document).filter(
            Document.status == 'processing'
        ).count()
        failed_documents = db.query(Document).filter(
            Document.status == 'failed'
        ).count()
        
        return {
            'total': total_documents,
            'completed': completed_documents,
            'processing': processing_documents,
            'failed': failed_documents
        }
    except Exception as e:
        logger.error(f'获取统计信息失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))