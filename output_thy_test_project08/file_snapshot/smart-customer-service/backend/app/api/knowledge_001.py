"""
知识库管理API
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import os
import uuid

from ..core.database import get_db
from ..core.config import settings
from ..models.knowledge import Document, DocumentStatus, KnowledgeChunk
from ..services.rag.base import rag_service
from ..services.graphrag.base import graphrag_service

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


class DocumentInfo(BaseModel):
    """文档信息"""
    id: int
    title: str
    filename: str
    file_type: str
    file_size: int
    status: str
    chunk_count: int
    description: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime


class ChunkInfo(BaseModel):
    """知识块信息"""
    id: int
    chunk_index: int
    content: str
    page_number: Optional[int] = None


class KnowledgeStats(BaseModel):
    """知识库统计"""
    total_documents: int
    total_chunks: int
    processing_documents: int
    completed_documents: int


class GraphQueryRequest(BaseModel):
    """图谱查询请求"""
    query: str = Field(..., min_length=1)
    top_k: int = Field(default=10, ge=1, le=50)


@router.post("/upload", response_model=DocumentInfo)
async def upload_document(
    file: UploadFile = File(...),
    title: str = None,
    description: str = None,
    category: str = None,
    db: Session = Depends(get_db)
):
    """
    上传文档到知识库
    """
    # 创建上传目录
    upload_dir = settings.UPLOAD_DIR
    os.makedirs(upload_dir, exist_ok=True)
    
    # 生成唯一文件名
    file_ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = os.path.join(upload_dir, unique_filename)
    
    # 保存文件
    try:
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 创建文档记录
        document = Document(
            title=title or file.filename,
            filename=file.filename,
            file_path=file_path,
            file_size=len(content),
            file_type=file_ext[1:] if file_ext else "unknown",
            description=description,
            category=category,
            status=DocumentStatus.PROCESSING.value
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # 异步处理文档（在实际应用中应该使用Celery等任务队列）
        await process_document(document.id, db)
        
        return DocumentInfo(
            id=document.id,
            title=document.title,
            filename=document.filename,
            file_type=document.file_type,
            file_size=document.file_size,
            status=document.status,
            chunk_count=document.chunk_count,
            description=document.description,
            category=document.category,
            created_at=document.created_at
        )
        
    except Exception as e:
        # 如果出错，删除已上传的文件
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"文档上传失败: {str(e)}")


async def process_document(document_id: int, db: Session):
    """
    处理文档：解析、向量化、构建知识图谱
    """
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        return
    
    try:
        # 读取文档内容
        file_content = ""
        file_ext = document.file_type.lower()
        
        if file_ext == 'pdf':
            import pypdf
            with open(document.file_path, 'rb') as f:
                pdf_reader = pypdf.PdfReader(f)
                for page in pdf_reader.pages:
                    file_content += page.extract_text()
        elif file_ext in ['txt', 'md']:
            with open(document.file_path, 'r', encoding='utf-8') as f:
                file_content = f.read()
        elif file_ext == 'docx':
            from docx import Document as DocxDocument
            doc = DocxDocument(document.file_path)
            file_content = '\n'.join([para.text for para in doc.paragraphs])
        else:
            # 默认尝试读取为文本
            with open(document.file_path, 'r', encoding='utf-8', errors='ignore') as f:
                file_content = f.read()
        
        # 使用RAG服务索引文档
        collection_name = f"doc_{document_id}"
        doc_ids = await rag_service.index_document(
            file_path=document.file_path,
            collection_name=collection_name,
            metadata={
                'document_id': document_id,
                'title': document.title,
                'category': document.category
            }
        )
        
        # 构建知识图谱
        chunks = []
        chunk_size = 1000
        for i in range(0, len(file_content), chunk_size):
            chunk_text = file_content[i:i + chunk_size]
            chunks.append({
                'text': chunk_text,
                'metadata': {
                    'document_id': document_id,
                    'chunk_index': i // chunk_size
                }
            })
        
        graph_stats = graphrag_service.build_knowledge_graph(
            documents=chunks,
            chunk_id=str(document_id)
        )
        
        # 更新文档状态
        document.status = DocumentStatus.COMPLETED.value
        document.chunk_count = len(chunks)
        db.commit()
        
    except Exception as e:
        document.status = DocumentStatus.FAILED.value
        db.commit()
        raise e


@router.get("/documents", response_model=List[DocumentInfo])
async def list_documents(
    skip: int = 0,
    limit: int = 50,
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    获取文档列表
    """
    query = db.query(Document)
    
    if category:
        query = query.filter(Document.category == category)
    
    documents = query.order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
    
    return [
        DocumentInfo(
            id=d.id,
            title=d.title,
            filename=d.filename,
            file_type=d.file_type,
            file_size=d.file_size,
            status=d.status,
            chunk_count=d.chunk_count,
            description=d.description,
            category=d.category,
            created_at=d.created_at
        )
        for d in documents
    ]


@router.get("/documents/{document_id}", response_model=DocumentInfo)
async def get_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """
    获取文档详情
    """
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    return DocumentInfo(
        id=document.id,
        title=document.title,
        filename=document.filename,
        file_type=document.file_type,
        file_size=document.file_size,
        status=document.status,
        chunk_count=document.chunk_count,
        description=document.description,
        category=document.category,
        created_at=document.created_at
    )


@router.get("/documents/{document_id}/chunks", response_model=List[ChunkInfo])
async def get_document_chunks(
    document_id: int,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    获取文档的知识块列表
    """
    chunks = db.query(KnowledgeChunk).filter(
        KnowledgeChunk.document_id == document_id
    ).order_by(KnowledgeChunk.chunk_index.asc()).offset(skip).limit(limit).all()
    
    return [
        ChunkInfo(
            id=c.id,
            chunk_index=c.chunk_index,
            content=c.content[:200] + "..." if len(c.content) > 200 else c.content,
            page_number=c.page_number
        )
        for c in chunks
    ]


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """
    删除文档
    """
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    # 删除文件
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    # 删除向量索引
    collection_name = f"doc_{document_id}"
    rag_service.delete_collection(collection_name)
    
    # 删除数据库记录
    db.delete(document)
    db.commit()
    
    return {"message": "文档已删除"}


@router.get("/stats", response_model=KnowledgeStats)
async def get_knowledge_stats(
    db: Session = Depends(get_db)
):
    """
    获取知识库统计信息
    """
    total_documents = db.query(Document).count()
    total_chunks = db.query(KnowledgeChunk).count()
    processing_documents = db.query(Document).filter(
        Document.status == DocumentStatus.PROCESSING.value
    ).count()
    completed_documents = db.query(Document).filter(
        Document.status == DocumentStatus.COMPLETED.value
    ).count()
    
    return KnowledgeStats(
        total_documents=total_documents,
        total_chunks=total_chunks,
        processing_documents=processing_documents,
        completed_documents=completed_documents
    )


@router.get("/graph/stats")
async def get_graph_stats():
    """
    获取知识图谱统计信息
    """
    stats = graphrag_service.get_statistics()
    return stats


@router.post("/graph/query")
async def query_graph(
    query: str = Field(..., min_length=1),
    top_k: int = Field(default=10, ge=1, le=50)
):
    """
    查询知识图谱
    """
    result = graphrag_service.graph_rag_query(query=query, top_k=top_k)
    return result