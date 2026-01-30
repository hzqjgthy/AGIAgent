"""
文档管理API
"""
import os
import shutil
from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from ..core.database import get_db
from ..models.user import User
from ..models.document import Document, DocumentStatus
from ..schemas.document import DocumentResponse, DocumentUploadResponse
from ..api.deps import get_current_active_user
from ..services.rag.document_processor import document_processor
from ..services.rag.rag_service import rag_service
from ..services.graphrag.graphrag_service import graphrag_service
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["文档管理"])

# 支持的文件类型
SUPPORTED_EXTENSIONS = {'.txt', '.md', '.pdf', '.docx', '.csv'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    use_graphrag: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    上传并处理文档
    """
    try:
        # 验证文件扩展名
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in SUPPORTED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的文件类型。支持的类型: {', '.join(SUPPORTED_EXTENSIONS)}"
            )
        
        # 读取文件内容
        content = await file.read()
        
        # 验证文件大小
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件过大。最大支持 {MAX_FILE_SIZE // (1024*1024)}MB"
            )
        
        # 创建上传目录
        upload_dir = Path("uploads/documents") / str(current_user.id)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存文件
        file_path = upload_dir / file.filename
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 创建文档记录
        document = Document(
            uploader_id=current_user.id,
            filename=file.filename,
            file_path=str(file_path),
            file_size=len(content),
            status=DocumentStatus.PENDING
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # 异步处理文档
        try:
            # 处理文档
            chunks = document_processor.process_document(
                file_path=str(file_path),
                file_type=file_ext
            )
            
            if not chunks:
                raise ValueError("文档处理失败: 未能提取文本内容")
            
            # 存储到向量数据库
            chunk_ids = []
            for i, chunk in enumerate(chunks):
                chunk_id = rag_service.add_document(
                    content=chunk['content'],
                    metadata={
                        'document_id': document.id,
                        'chunk_index': i,
                        'page_number': chunk.get('page_number', i + 1),
                        'user_id': current_user.id
                    }
                )
                chunk_ids.append(chunk_id)
            
            # 如果启用GraphRAG，构建知识图谱
            entity_count = 0
            relation_count = 0
            if use_graphrag:
                # 提取实体和关系
                full_text = "\n".join([chunk['content'] for chunk in chunks])
                
                # 构建图谱
                result = await graphrag_service.build_graph_from_text(
                    text=full_text,
                    document_id=document.id
                )
                
                entity_count = result.get('entity_count', 0)
                relation_count = result.get('relation_count', 0)
            
            # 更新文档状态
            document.status = DocumentStatus.COMPLETED
            document.chunk_count = len(chunks)
            document.processing_details = {
                'rag_enabled': True,
                'graphrag_enabled': use_graphrag,
                'entity_count': entity_count,
                'relation_count': relation_count,
                'chunk_ids': chunk_ids
            }
            db.commit()
            
            logger.info(
                f"文档处理成功: {file.filename}, "
                f"块数: {len(chunks)}, "
                f"实体: {entity_count}, "
                f"关系: {relation_count}"
            )
            
        except Exception as e:
            # 处理失败
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            db.commit()
            
            # 删除已上传的文件
            if file_path.exists():
                file_path.unlink()
            
            logger.error(f"文档处理失败: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"文档处理失败: {str(e)}"
            )
        
        return DocumentUploadResponse(
            id=document.id,
            filename=document.filename,
            status=document.status,
            chunk_count=document.chunk_count,
            message="文档上传并处理成功"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文档上传失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"上传失败: {str(e)}"
        )


@router.get("", response_model=List[DocumentResponse])
async def list_documents(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取用户的文档列表
    """
    documents = db.query(Document).filter(
        Document.uploader_id == current_user.id
    ).order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
    
    return documents


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    获取单个文档详情
    """
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.uploader_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> None:
    """
    删除文档
    """
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.uploader_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    try:
        # 删除向量数据库中的数据
        if document.processing_details and 'chunk_ids' in document.processing_details:
            for chunk_id in document.processing_details['chunk_ids']:
                rag_service.delete_document(chunk_id)
        
        # 删除文件
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
        
        # 删除数据库记录
        db.delete(document)
        db.commit()
        
        logger.info(f"用户 {current_user.username} 删除文档 {document_id}")
        
    except Exception as e:
        logger.error(f"删除文档失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除失败: {str(e)}"
        )


@router.post("/reprocess/{document_id}", response_model=DocumentUploadResponse)
async def reprocess_document(
    document_id: int,
    use_graphrag: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
) -> Any:
    """
    重新处理文档
    """
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.uploader_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    try:
        # 删除旧的处理结果
        if document.processing_details and 'chunk_ids' in document.processing_details:
            for chunk_id in document.processing_details['chunk_ids']:
                rag_service.delete_document(chunk_id)
        
        # 重新处理文档
        file_ext = Path(document.filename).suffix.lower()
        chunks = document_processor.process_document(
            file_path=document.file_path,
            file_type=file_ext
        )
        
        if not chunks:
            raise ValueError("文档处理失败")
        
        # 重新存储
        chunk_ids = []
        for i, chunk in enumerate(chunks):
            chunk_id = rag_service.add_document(
                content=chunk['content'],
                metadata={
                    'document_id': document.id,
                    'chunk_index': i,
                    'page_number': chunk.get('page_number', i + 1),
                    'user_id': current_user.id
                }
            )
            chunk_ids.append(chunk_id)
        
        # 重新构建图谱
        entity_count = 0
        relation_count = 0
        if use_graphrag:
            full_text = "\n".join([chunk['content'] for chunk in chunks])
            result = await graphrag_service.build_graph_from_text(
                text=full_text,
                document_id=document.id
            )
            entity_count = result.get('entity_count', 0)
            relation_count = result.get('relation_count', 0)
        
        # 更新状态
        document.status = DocumentStatus.COMPLETED
        document.chunk_count = len(chunks)
        document.processing_details = {
            'rag_enabled': True,
            'graphrag_enabled': use_graphrag,
            'entity_count': entity_count,
            'relation_count': relation_count,
            'chunk_ids': chunk_ids
        }
        db.commit()
        
        return DocumentUploadResponse(
            id=document.id,
            filename=document.filename,
            status=document.status,
            chunk_count=document.chunk_count,
            message="文档重新处理成功"
        )
        
    except Exception as e:
        document.status = DocumentStatus.FAILED
        document.error_message = str(e)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"重新处理失败: {str(e)}"
        )