from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
import os
import shutil
from app.core.config import settings
from app.db.database import get_db
from app.models.user import User
from app.models.document import Document, DocumentChunk
from app.models.knowledge import KnowledgeEntity, KnowledgeRelation
from app.api.deps import get_current_active_user, get_current_admin_user
from app.services.rag.document_processor import DocumentProcessor
from app.services.rag.vector_store import get_vector_store
from app.services.graphrag.graph_service import get_graph_service
from loguru import logger
import uuid

router = APIRouter(prefix='/documents', tags=['文档管理'])

class DocumentResponse(BaseModel):
    """文档响应"""
    id: int
    filename: str
    file_size: int
    file_type: str
    status: str
    vectorized: bool
    created_at: datetime
    updated_at: Optional[datetime] = None
    chunk_count: Optional[int] = None
    
    class Config:
        from_attributes = True

class DocumentListResponse(BaseModel):
    """文档列表响应"""
    total: int
    documents: List[DocumentResponse]

class DeleteResponse(BaseModel):
    """删除响应"""
    message: str
    document_id: int

class StatsResponse(BaseModel):
    """统计响应"""
    total_documents: int
    total_chunks: int
    processed_documents: int
    vectorized_documents: int
    total_entities: int
    total_relations: int

document_processor = DocumentProcessor()
vector_store = get_vector_store()
graph_service = get_graph_service()

@router.post('/upload', response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    上传并处理文档
    
    Args:
        file: 上传的文件
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        处理后的文档信息
    """
    try:
        # 验证文件类型
        file_extension = os.path.splitext(file.filename)[1].lower()
        if file_extension not in settings.ALLOWED_FILE_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'不支持的文件类型。允许的类型: {", ".join(settings.ALLOWED_FILE_EXTENSIONS)}'
            )
        
        # 验证文件大小
        file_content = await file.read()
        file_size = len(file_content)
        
        if file_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'文件大小超过限制 ({settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB)'
            )
        
        # 创建文档记录
        document = Document(
            filename=file.filename,
            file_path=f'',  # 稍后设置
            file_size=file_size,
            file_type=file_extension[1:],  # 去掉点号
            status='uploading',
            vectorized=False,
            uploaded_by=current_user.id
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # 保存文件
        upload_dir = settings.KNOWLEDGE_BASE_PATH
        os.makedirs(upload_dir, exist_ok=True)
        
        safe_filename = f'{document.id}_{file.filename}'
        file_path = os.path.join(upload_dir, safe_filename)
        
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        # 更新文件路径
        document.file_path = file_path
        document.status = 'processing'
        db.commit()
        
        logger.info(f'✅ Document uploaded: {file.filename} (ID: {document.id})')
        
        # 异步处理文档
        try:
            # 提取文本
            text, metadata = document_processor.extract_text(file_path, file_extension)
            
            if not text:
                raise ValueError('无法从文件中提取文本')
            
            # 分块
            chunks = document_processor.chunk_text(text)
            
            if not chunks:
                raise ValueError('文本分块失败')
            
            # 存储分块到数据库
            chunk_ids = []
            for i, chunk_text in enumerate(chunks):
                chunk = DocumentChunk(
                    document_id=document.id,
                    chunk_index=i,
                    content=chunk_text,
                    page_number=metadata.get('page', i + 1),
                    metadata=metadata
                )
                db.add(chunk)
                db.flush()
                chunk_ids.append(str(chunk.id))
            
            # 向量化
            chunk_texts = [chunk.content for chunk in chunks]
            metadatas = [
                {
                    'document_id': document.id,
                    'filename': file.filename,
                    **metadata
                }
                for _ in chunks
            ]
            
            vector_store.add_documents(
                texts=chunk_texts,
                metadatas=metadatas,
                ids=chunk_ids
            )
            
            # 构建知识图谱
            graph_stats = graph_service.build_graph_from_text(text, document.id)
            
            # 更新文档状态
            document.status = 'ready'
            document.vectorized = True
            document.chunk_count = len(chunks)
            document.processed_at = datetime.utcnow()
            db.commit()
            
            logger.info(f'✅ Document processed: {document.id}, chunks: {len(chunks)}, entities: {graph_stats.get("entities", 0)}')
            
        except Exception as e:
            logger.error(f'❌ Document processing failed: {str(e)}')
            document.status = 'error'
            document.error_message = str(e)
            db.commit()
        
        db.refresh(document)
        return document
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'❌ Document upload failed: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'文档上传失败: {str(e)}'
        )

@router.get('/', response_model=DocumentListResponse)
async def list_documents(
    skip: int = 0,
    limit: int = 20,
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取文档列表
    
    Args:
        skip: 跳过数量
        limit: 返回数量限制
        status_filter: 状态过滤
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        文档列表
    """
    try:
        query = db.query(Document)
        
        # 非管理员只能看到自己上传的文档
        if not current_user.is_admin:
            query = query.filter(Document.uploaded_by == current_user.id)
        
        # 状态过滤
        if status_filter:
            query = query.filter(Document.status == status_filter)
        
        # 总数
        total = query.count()
        
        # 分页查询
        documents = query.order_by(
            Document.created_at.desc()
        ).offset(skip).limit(limit).all()
        
        return DocumentListResponse(
            total=total,
            documents=documents
        )
    except Exception as e:
        logger.error(f'❌ Failed to list documents: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='获取文档列表失败'
        )

@router.get('/{document_id}', response_model=DocumentResponse)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取文档详情
    
    Args:
        document_id: 文档ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        文档详情
    """
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='文档不存在'
            )
        
        # 权限检查
        if not current_user.is_admin and document.uploaded_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='无权访问此文档'
            )
        
        return document
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'❌ Failed to get document: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='获取文档详情失败'
        )

@router.delete('/{document_id}', response_model=DeleteResponse)
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    删除文档
    
    Args:
        document_id: 文档ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        删除结果
    """
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='文档不存在'
            )
        
        # 权限检查
        if not current_user.is_admin and document.uploaded_by != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='无权删除此文档'
            )
        
        # 删除文件
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
        
        # 删除向量库中的文档
        chunks = db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).all()
        
        chunk_ids = [str(chunk.id) for chunk in chunks]
        if chunk_ids:
            vector_store.delete(chunk_ids)
        
        # 删除数据库记录（级联删除分块）
        db.delete(document)
        db.commit()
        
        logger.info(f'✅ Document deleted: {document_id}')
        
        return DeleteResponse(
            message='文档删除成功',
            document_id=document_id
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'❌ Failed to delete document: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='删除文档失败'
        )

@router.get('/stats/overview', response_model=StatsResponse)
async def get_document_stats(
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    获取文档统计信息（管理员）
    
    Args:
        current_user: 当前用户（管理员）
        db: 数据库会话
        
    Returns:
        统计信息
    """
    try:
        # 文档统计
        total_documents = db.query(Document).count()
        processed_documents = db.query(Document).filter(
            Document.status == 'ready'
        ).count()
        vectorized_documents = db.query(Document).filter(
            Document.vectorized == True
        ).count()
        
        # 分块统计
        total_chunks = db.query(DocumentChunk).count()
        
        # 知识图谱统计
        total_entities = db.query(KnowledgeEntity).count()
        total_relations = db.query(KnowledgeRelation).count()
        
        return StatsResponse(
            total_documents=total_documents,
            total_chunks=total_chunks,
            processed_documents=processed_documents,
            vectorized_documents=vectorized_documents,
            total_entities=total_entities,
            total_relations=total_relations
        )
    except Exception as e:
        logger.error(f'❌ Failed to get document stats: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='获取统计信息失败'
        )

@router.post('/{document_id}/reprocess', response_model=DocumentResponse)
async def reprocess_document(
    document_id: int,
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    重新处理文档（管理员）
    
    Args:
        document_id: 文档ID
        current_user: 当前用户（管理员）
        db: 数据库会话
        
    Returns:
        处理后的文档信息
    """
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='文档不存在'
            )
        
        # 删除现有的分块和向量
        chunks = db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).all()
        
        chunk_ids = [str(chunk.id) for chunk in chunks]
        if chunk_ids:
            vector_store.delete(chunk_ids)
        
        for chunk in chunks:
            db.delete(chunk)
        
        db.commit()
        
        # 重新处理
        document.status = 'processing'
        document.vectorized = False
        db.commit()
        
        # 提取文本
        file_extension = os.path.splitext(document.filename)[1].lower()
        text, metadata = document_processor.extract_text(document.file_path, file_extension)
        
        if not text:
            raise ValueError('无法从文件中提取文本')
        
        # 分块
        chunks = document_processor.chunk_text(text)
        
        # 存储分块
        chunk_ids = []
        for i, chunk_text in enumerate(chunks):
            chunk = DocumentChunk(
                document_id=document.id,
                chunk_index=i,
                content=chunk_text,
                page_number=metadata.get('page', i + 1),
                metadata=metadata
            )
            db.add(chunk)
            db.flush()
            chunk_ids.append(str(chunk.id))
        
        # 向量化
        chunk_texts = [chunk.content for chunk in chunks]
        metadatas = [
            {
                'document_id': document.id,
                'filename': document.filename,
                **metadata
            }
            for _ in chunks
        ]
        
        vector_store.add_documents(
            texts=chunk_texts,
            metadatas=metadatas,
            ids=chunk_ids
        )
        
        # 构建知识图谱
        graph_service.build_graph_from_text(text, document.id)
        
        # 更新状态
        document.status = 'ready'
        document.vectorized = True
        document.chunk_count = len(chunks)
        document.processed_at = datetime.utcnow()
        db.commit()
        
        db.refresh(document)
        logger.info(f'✅ Document reprocessed: {document_id}')
        
        return document
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f'❌ Failed to reprocess document: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'重新处理文档失败: {str(e)}'
        )