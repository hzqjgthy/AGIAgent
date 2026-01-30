from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
import aiofiles
from pathlib import Path

from app.core.database import get_db
from app.core.config import settings
from app.models.document import Document, DocumentStatus, DocumentType, KnowledgeBase
from app.models.user import User
from app.api.auth import get_current_user
from app.services.rag.retriever import rag_retriever
from app.services.graph.graph_rag import graph_rag_service
from langchain.schema import Document as LangchainDocument
from loguru import logger

router = APIRouter()

class DocumentResponse(BaseModel):
    id: int
    title: str
    filename: str
    file_type: str
    status: str
    chunk_count: int
    created_at: datetime

class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    total: int
    page: int
    page_size: int

@router.post('/upload', response_model=DocumentResponse)
async def upload_document(
    knowledge_base_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """上传文档到知识库"""
    # 检查知识库是否存在
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == knowledge_base_id
    ).first()
    
    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='知识库不存在'
        )
    
    # 检查权限
    if kb.owner_id != current_user.id and not kb.is_public:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权限访问此知识库'
        )
    
    # 确定文件类型
    file_ext = Path(file.filename).suffix.lower()
    file_type_map = {
        '.pdf': DocumentType.PDF,
        '.txt': DocumentType.TXT,
        '.md': DocumentType.MD,
        '.docx': DocumentType.DOCX,
        '.html': DocumentType.HTML
    }
    
    doc_type = file_type_map.get(file_ext)
    if not doc_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'不支持的文件类型: {file_ext}'
        )
    
    # 保存文件
    upload_dir = os.path.join(settings.UPLOAD_DIR, str(knowledge_base_id))
    os.makedirs(upload_dir, exist_ok=True)
    
    file_path = os.path.join(upload_dir, f'{datetime.now().timestamp()}_{file.filename}')
    
    async with aiofiles.open(file_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    # 创建文档记录
    document = Document(
        title=Path(file.filename).stem,
        filename=file.filename,
        file_path=file_path,
        file_size=len(content),
        file_type=doc_type,
        status=DocumentStatus.PROCESSING,
        knowledge_base_id=knowledge_base_id,
        uploaded_by=current_user.id
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # 异步处理文档（在实际应用中应该使用后台任务）
    try:
        await process_document(document, kb.name, db)
    except Exception as e:
        logger.error(f'文档处理失败: {e}')
        document.status = DocumentStatus.FAILED
        document.error_message = str(e)
        db.commit()
    
    return document

async def process_document(document: Document, collection_name: str, db: Session):
    """处理文档：分块、向量化、图构建"""
    from app.services.document_processor import DocumentProcessor
    
    processor = DocumentProcessor()
    
    # 解析文档内容
    text_content = await processor.parse_document(document.file_path, document.file_type)
    
    # 分块
    chunks = processor.split_text(text_content)
    document.chunk_count = len(chunks)
    
    # 创建文档对象
    documents = [
        LangchainDocument(
            page_content=chunk,
            metadata={
                'document_id': document.id,
                'chunk_index': i,
                'source': document.filename
            }
        )
        for i, chunk in enumerate(chunks)
    ]
    
    # 添加到向量数据库
    await rag_retriever.add_documents(documents, collection_name)
    
    # 构建知识图谱
    try:
        from llama_index.core import Document as LlamaDocument
        llama_docs = [LlamaDocument(text=chunk) for chunk in chunks]
        await graph_rag_service.build_graph_from_documents(llama_docs, document.knowledge_base_id)
    except Exception as e:
        logger.warning(f'图谱构建失败: {e}')
    
    # 更新状态
    document.status = DocumentStatus.COMPLETED
    db.commit()

@router.get('/list', response_model=DocumentListResponse)
async def list_documents(
    knowledge_base_id: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取文档列表"""
    query = db.query(Document)
    
    if knowledge_base_id:
        query = query.filter(Document.knowledge_base_id == knowledge_base_id)
    
    # 只返回用户有权限的文档
    user_kb_ids = [kb.id for kb in current_user.knowledge_bases]
    query = query.filter(Document.knowledge_base_id.in_(user_kb_ids))
    
    total = query.count()
    documents = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return {
        'documents': documents,
        'total': total,
        'page': page,
        'page_size': page_size
    }

@router.delete('/{document_id}')
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除文档"""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 检查权限
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == document.knowledge_base_id
    ).first()
    
    if kb.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权限删除此文档'
        )
    
    # 删除文件
    try:
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
    except Exception as e:
        logger.warning(f'文件删除失败: {e}')
    
    db.delete(document)
    db.commit()
    
    return {'message': '文档已删除'}

@router.get('/{document_id}', response_model=DocumentResponse)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取文档详情"""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    return document