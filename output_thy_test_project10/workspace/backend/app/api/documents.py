"""
文档管理相关API路由
"""
import os
import asyncio
from datetime import datetime
from typing import Any, List
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.database import get_db, User, Document, KnowledgeEntry
from app.models.schemas import DocumentResponse, DocumentCreate
from app.utils.auth import get_current_user
from app.services.rag.vector_rag import vector_rag_service
from app.services.graphrag.graph_rag import graph_rag_service
from loguru import logger


router = APIRouter()

# 支持的文件类型
ALLOWED_EXTENSIONS = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "text/plain": ".txt",
    "text/markdown": ".md"
}

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


async def process_document(document_id: int, file_path: str, db: Session):
    """
    异步处理文档：提取文本、创建索引
    """
    try:
        # 更新文档状态为处理中
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            return
        
        document.status = "processing"
        db.commit()
        
        # 提取文本
        text_content = ""
        file_ext = Path(file_path).suffix.lower()
        
        if file_ext == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            for page in reader.pages:
                text_content += page.extract_text() + "\n"
        
        elif file_ext == ".docx":
            from docx import Document as DocxDocument
            doc = DocxDocument(file_path)
            for para in doc.paragraphs:
                text_content += para.text + "\n"
        
        elif file_ext in [".txt", ".md"]:
            # 尝试多种编码
            for encoding in ["utf-8", "gbk", "utf-16"]:
                try:
                    with open(file_path, "r", encoding=encoding) as f:
                        text_content = f.read()
                    break
                except UnicodeDecodeError:
                    continue
        
        if not text_content.strip():
            document.status = "error"
            document.error_message = "无法提取文本内容"
            db.commit()
            return
        
        # 文本分块
        chunk_size = settings.CHUNK_SIZE
        overlap = settings.CHUNK_OVERLAP
        chunks = []
        
        start = 0
        while start < len(text_content):
            end = start + chunk_size
            chunk = text_content[start:end]
            chunks.append(chunk)
            start = end - overlap
        
        # 向量化并索引到Qdrant
        vectors_data = []
        for idx, chunk in enumerate(chunks):
            vectors_data.append({
                "content": chunk,
                "metadata": {
                    "doc_id": document_id,
                    "filename": document.filename,
                    "chunk_index": idx
                }
            })
        
        if vectors_data:
            vector_rag_service.index_documents(vectors_data)
        
        # 索引到Neo4j图数据库
        try:
            graph_rag_service.index_document(
                doc_id=document_id,
                content=text_content,
                metadata={"filename": document.filename}
            )
        except Exception as e:
            logger.warning(f"图数据库索引失败: {e}")
        
        # 更新文档状态为已索引
        document.status = "indexed"
        document.processed_at = datetime.utcnow()
        document.chunk_count = len(chunks)
        db.commit()
        
        logger.success(f"文档 {document.filename} 处理完成，共 {len(chunks)} 个分块")
        
    except Exception as e:
        logger.error(f"处理文档 {document_id} 时出错: {e}")
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            document.status = "error"
            document.error_message = str(e)
            db.commit()


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    上传文档并创建索引
    """
    # 验证文件类型
    if file.content_type not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型。支持的类型: {', '.join(ALLOWED_EXTENSIONS.keys())}"
        )
    
    # 验证文件大小
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件大小超过限制（最大10MB）"
        )
    
    # 保存文件
    upload_dir = Path("data/uploads")
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_ext = ALLOWED_EXTENSIONS[file.content_type]
    filename = f"{timestamp}_{file.filename}"
    file_path = upload_dir / filename
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    # 创建文档记录
    document = Document(
        user_id=current_user.id,
        filename=file.filename,
        file_type=file.content_type.split("/")[-1],
        file_size=len(content),
        file_path=str(file_path),
        status="processing"
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # 异步处理文档
    asyncio.create_task(process_document(document.id, str(file_path), db))
    
    return document


@router.get("", response_model=List[DocumentResponse])
async def get_documents(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取用户上传的所有文档
    """
    documents = db.query(Document).filter(
        Document.user_id == current_user.id
    ).order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
    
    return documents


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    获取指定文档的详细信息
    """
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    删除指定文档及其索引
    """
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    # 删除文件
    try:
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
    except Exception as e:
        logger.warning(f"删除文件失败: {e}")
    
    # 从向量数据库删除
    try:
        vector_rag_service.client.delete(
            collection_name=vector_rag_service.collection_name,
            points_selector={
                "filter": {
                    "must": [
                        {"key": "doc_id", "match": {"integer": document_id}}
                    ]
                }
            }
        )
    except Exception as e:
        logger.warning(f"从向量数据库删除失败: {e}")
    
    # 从图数据库删除
    try:
        graph_rag_service.delete_document(document_id)
    except Exception as e:
        logger.warning(f"从图数据库删除失败: {e}")
    
    # 从数据库删除记录
    db.delete(document)
    db.commit()
    
    return None


@router.post("/{document_id}/reindex", response_model=DocumentResponse)
async def reindex_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    重新索引文档
    """
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.user_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    if not os.path.exists(document.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文件不存在"
        )
    
    # 异步重新处理
    asyncio.create_task(process_document(document_id, document.file_path, db))
    
    return document