"""
知识库管理API路由
提供文档上传、管理和检索功能
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field
from datetime import datetime
import os
import aiofiles
from pathlib import Path

from app.core.database import get_db
from app.core.config import settings
from app.models.database import Document, DocumentChunk
from app.services.rag_service import rag_service
from app.services.graphrag_service import graphrag_service


router = APIRouter(prefix="/knowledge", tags=["知识库管理"])


class DocumentUploadResponse(BaseModel):
    """文档上传响应"""
    id: int
    title: str
    file_type: str
    file_size: int
    chunk_count: int
    message: str


class DocumentInfo(BaseModel):
    """文档信息"""
    id: int
    title: str
    file_type: Optional[str]
    file_size: Optional[int]
    chunk_count: int
    is_active: bool
    created_at: datetime


class SearchQuery(BaseModel):
    """搜索查询"""
    query: str = Field(..., description="搜索关键词", min_length=1)
    top_k: int = Field(5, description="返回结果数量", ge=1, le=20)
    use_graph: bool = Field(False, description="是否使用图谱搜索")


class SearchResult(BaseModel):
    """搜索结果"""
    content: str
    metadata: dict
    score: float
    doc_id: int
    title: str


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    上传文档到知识库
    
    支持的格式：PDF, DOCX, TXT, MD
    """
    try:
        # 1. 验证文件类型
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的文件类型。支持的类型：{', '.join(settings.ALLOWED_EXTENSIONS)}"
            )
        
        # 2. 创建上传目录
        upload_dir = Path(settings.UPLOAD_DIR)
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # 3. 保存文件
        file_path = upload_dir / f"{datetime.utcnow().timestamp()}_{file.filename}"
        
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        file_size = len(content)
        
        # 4. 提取文本内容
        text_content = await _extract_text_from_file(file_path, file_ext)
        
        if not text_content or len(text_content.strip()) < 10:
            # 清理文件
            os.remove(file_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="无法从文件中提取有效内容"
            )
        
        # 5. 创建数据库记录
        doc_title = title or Path(file.filename).stem
        document = Document(
            title=doc_title,
            content=text_content,
            file_path=str(file_path),
            file_type=file_ext,
            file_size=file_size,
            uploaded_by=1  # 默认用户ID
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # 6. 添加到RAG向量数据库
        chunk_ids = await rag_service.add_document(
            doc_id=document.id,
            title=doc_title,
            content=text_content,
            metadata={"file_type": file_ext, "file_size": file_size}
        )
        
        # 7. 创建知识图谱
        graph_stats = await graphrag_service.create_knowledge_graph(
            doc_id=document.id,
            title=doc_title,
            content=text_content,
            metadata={"file_type": file_ext}
        )
        
        # 8. 更新文档的chunk数量
        document.chunk_count = len(chunk_ids)
        db.commit()
        
        return DocumentUploadResponse(
            id=document.id,
            title=doc_title,
            file_type=file_ext,
            file_size=file_size,
            chunk_count=len(chunk_ids),
            message=f"文档上传成功。创建了 {len(chunk_ids)} 个文本块和 {graph_stats['nodes']} 个知识图谱节点。"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"上传文档失败: {str(e)}"
        )


async def _extract_text_from_file(file_path: Path, file_ext: str) -> str:
    """从文件中提取文本"""
    try:
        if file_ext == ".txt" or file_ext == ".md":
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                return await f.read()
        
        elif file_ext == ".pdf":
            try:
                import pypdf
                text = ""
                with open(file_path, 'rb') as f:
                    pdf_reader = pypdf.PdfReader(f)
                    for page in pdf_reader.pages:
                        text += page.extract_text() + "\n"
                return text
            except:
                # 如果pypdf失败，尝试pdfplumber
                import pdfplumber
                text = ""
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        text += page.extract_text() + "\n"
                return text
        
        elif file_ext == ".docx":
            from docx import Document
            doc = Document(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text
        
        else:
            return ""
            
    except Exception as e:
        raise Exception(f"提取文本失败: {str(e)}")


@router.get("/documents", response_model=List[DocumentInfo])
async def get_documents(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    获取知识库文档列表
    """
    try:
        documents = db.query(Document).order_by(
            Document.created_at.desc()
        ).offset(skip).limit(limit).all()
        
        return [
            DocumentInfo(
                id=doc.id,
                title=doc.title,
                file_type=doc.file_type,
                file_size=doc.file_size,
                chunk_count=doc.chunk_count,
                is_active=doc.is_active,
                created_at=doc.created_at
            )
            for doc in documents
        ]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文档列表失败: {str(e)}"
        )


@router.get("/documents/{document_id}")
async def get_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """
    获取文档详情
    """
    try:
        document = db.query(Document).filter(
            Document.id == document_id
        ).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        # 获取文档的chunks
        chunks = db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).order_by(DocumentChunk.chunk_index).all()
        
        return {
            "id": document.id,
            "title": document.title,
            "content": document.content,
            "file_type": document.file_type,
            "file_size": document.file_size,
            "chunk_count": document.chunk_count,
            "chunks": [
                {
                    "id": chunk.id,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "metadata": chunk.metadata
                }
                for chunk in chunks[:10]  # 只返回前10个chunks
            ],
            "created_at": document.created_at
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文档详情失败: {str(e)}"
        )


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """
    删除文档
    """
    try:
        document = db.query(Document).filter(
            Document.id == document_id
        ).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在"
            )
        
        # 删除文件
        if document.file_path and os.path.exists(document.file_path):
            os.remove(document.file_path)
        
        # 从向量数据库删除
        await rag_service.delete_document(document_id)
        
        # 从数据库删除（会级联删除chunks）
        db.delete(document)
        db.commit()
        
        return {"message": "文档已删除"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除文档失败: {str(e)}"
        )


@router.post("/search", response_model=List[SearchResult])
async def search_knowledge(query: SearchQuery):
    """
    在知识库中搜索
    
    支持向量搜索和图谱搜索
    """
    try:
        if query.use_graph:
            # 使用图谱搜索
            results = await graphrag_service.search_graph(
                query=query.query,
                limit=query.top_k
            )
            
            return [
                SearchResult(
                    content=f"实体：{r['name']}\n类型：{r['type']}",
                    metadata=r,
                    score=1.0,
                    doc_id=r.get('doc_id', 0),
                    title=r['name']
                )
                for r in results
            ]
        else:
            # 使用向量搜索
            results = await rag_service.search(
                query=query.query,
                top_k=query.top_k
            )
            
            return [
                SearchResult(
                    content=r['content'],
                    metadata=r['metadata'],
                    score=r['score'],
                    doc_id=r['doc_id'],
                    title=r['title']
                )
                for r in results
            ]
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"搜索失败: {str(e)}"
        )


@router.get("/stats")
async def get_knowledge_stats(db: Session = Depends(get_db)):
    """
    获取知识库统计信息
    """
    try:
        # 获取文档统计
        total_docs = db.query(Document).count()
        total_chunks = db.query(DocumentChunk).count()
        
        # 获取RAG统计
        rag_stats = await rag_service.health_check()
        
        # 获取GraphRAG统计
        graph_stats = await graphrag_service.get_graph_statistics()
        
        return {
            "documents": {
                "total": total_docs,
                "chunks": total_chunks
            },
            "rag": {
                "vector_count": rag_stats.get("document_count", 0),
                "status": rag_stats.get("status", "unknown")
            },
            "graph": {
                "nodes": graph_stats.get("total_nodes", 0),
                "edges": graph_stats.get("total_edges", 0),
                "entity_types": graph_stats.get("entity_types", [])
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取统计信息失败: {str(e)}"
        )


@router.get("/graph/entities/{entity_name}")
async def get_entity_graph(
    entity_name: str,
    max_depth: int = 2
):
    """
    获取实体的知识图谱
    """
    try:
        graph_data = await graphrag_service.get_entity_relationships(
            entity_name=entity_name,
            max_depth=max_depth
        )
        
        return graph_data
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取实体图谱失败: {str(e)}"
        )