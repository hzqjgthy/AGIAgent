from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
import aiofiles
import os
from pathlib import Path

from ..core.database import get_db
from ..core.security import get_current_active_user
from ..core.config import settings
from ..rag.rag_service import rag_service
from ..graphrag.graphrag_service import graphrag_service
from ..models.models import User, Document
from loguru import logger

router = APIRouter(prefix='/knowledge', tags=['知识库'])

# Pydantic模型
class DocumentUploadResponse(BaseModel):
    id: int
    title: str
    filename: str
    file_type: str
    file_size: int
    is_processed: bool
    chunk_count: int
    created_at: str
    
    class Config:
        from_attributes = True

class DocumentListResponse(BaseModel):
    id: int
    title: str
    filename: str
    file_type: str
    file_size: int
    is_processed: bool
    chunk_count: int
    created_at: str
    
    class Config:
        from_attributes = True

class KnowledgeStats(BaseModel):
    total_documents: int
    total_chunks: int
    graph_entities: int
    graph_relations: int

def get_file_extension(filename: str) -> str:
    """获取文件扩展名"""
    return Path(filename).suffix.lower()

async def process_document(file_path: str, filename: str, document_id: int, db: Session):
    """处理文档并添加到知识库"""
    try:
        # 读取文件内容
        ext = get_file_extension(filename)
        content = ''
        
        if ext == '.pdf':
            import pypdf
            with open(file_path, 'rb') as f:
                pdf_reader = pypdf.PdfReader(f)
                for page in pdf_reader.pages:
                    content += page.extract_text()
        
        elif ext == '.txt':
            async with aiofiles.open(file_path, mode='r', encoding='utf-8') as f:
                content = await f.read()
        
        elif ext == '.md':
            async with aiofiles.open(file_path, mode='r', encoding='utf-8') as f:
                content = await f.read()
        
        elif ext == '.docx':
            from docx import Document as DocxDocument
            doc = DocxDocument(file_path)
            content = '\n'.join([para.text for para in doc.paragraphs])
        
        else:
            logger.warning(f'不支持的文件类型: {ext}')
            return
        
        if not content.strip():
            logger.warning(f'文档内容为空: {filename}')
            return
        
        # 添加到RAG向量数据库
        texts = [content]
        metadatas = [{'source': filename, 'document_id': document_id}]
        rag_service.add_documents(texts, metadatas)
        
        # 提取知识图谱
        if settings.GRAPH_ENTITY_EXTRACTION or settings.GRAPH_RELATIONSHIP_EXTRACTION:
            kg = graphrag_service.extract_knowledge_graph(content)
            graphrag_service.add_knowledge_graph(kg, document_id=document_id)
        
        # 更新数据库
        document = db.query(Document).filter(Document.id == document_id).first()
        if document:
            document.is_processed = True
            # 估算chunk数量
            document.chunk_count = len(content) // settings.CHUNK_SIZE + 1
            db.commit()
        
        logger.info(f'文档处理完成: {filename}')
        
    except Exception as e:
        logger.error(f'处理文档失败: {str(e)}')

@router.post('/upload', response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """上传文档到知识库"""
    try:
        # 验证文件类型
        file_ext = get_file_extension(file.filename)
        if file_ext not in settings.ALLOWED_FILE_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'不支持的文件类型。支持的类型: {", ".join(settings.ALLOWED_FILE_TYPES)}'
            )
        
        # 读取文件内容
        content = await file.read()
        file_size = len(content)
        
        # 验证文件大小
        if file_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f'文件大小超过限制 ({settings.MAX_UPLOAD_SIZE} bytes)'
            )
        
        # 保存文件
        upload_dir = './uploads'
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, f'{current_user.id}_{file.filename}')
        
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)
        
        # 创建数据库记录
        document = Document(
            title=title or file.filename,
            filename=file.filename,
            file_type=file_ext,
            file_size=file_size,
            uploader_id=current_user.id,
            is_processed=False,
            chunk_count=0
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # 异步处理文档
        import asyncio
        asyncio.create_task(process_document(file_path, file.filename, document.id, db))
        
        return DocumentUploadResponse(
            id=document.id,
            title=document.title,
            filename=document.filename,
            file_type=document.file_type,
            file_size=document.file_size,
            is_processed=document.is_processed,
            chunk_count=document.chunk_count,
            created_at=document.created_at.isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'上传文档失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'上传文档失败: {str(e)}'
        )

@router.get('/documents', response_model=List[DocumentListResponse])
async def get_documents(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取文档列表"""
    try:
        query = db.query(Document)
        
        # 非管理员只能看到自己上传的文档
        if not current_user.is_admin:
            query = query.filter(Document.uploader_id == current_user.id)
        
        documents = query.order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
        
        return [
            DocumentListResponse(
                id=doc.id,
                title=doc.title,
                filename=doc.filename,
                file_type=doc.file_type,
                file_size=doc.file_size,
                is_processed=doc.is_processed,
                chunk_count=doc.chunk_count,
                created_at=doc.created_at.isoformat()
            )
            for doc in documents
        ]
    except Exception as e:
        logger.error(f'获取文档列表失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取文档列表失败: {str(e)}'
        )

@router.delete('/documents/{document_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除文档"""
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='文档不存在'
            )
        
        # 检查权限
        if not current_user.is_admin and document.uploader_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='无权删除此文档'
            )
        
        # 删除文件
        file_path = os.path.join('./uploads', f'{document.uploader_id}_{document.filename}')
        if os.path.exists(file_path):
            os.remove(file_path)
        
        # 删除数据库记录
        db.delete(document)
        db.commit()
        
        logger.info(f'删除文档: {document.filename}')
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'删除文档失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'删除文档失败: {str(e)}'
        )

@router.get('/stats', response_model=KnowledgeStats)
async def get_knowledge_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取知识库统计信息"""
    try:
        # 获取文档统计
        total_documents = db.query(Document).count()
        total_chunks = db.query(Document).filter(Document.is_processed == True).count()
        
        # 获取知识图谱统计
        graph_stats = graphrag_service.get_statistics()
        
        return KnowledgeStats(
            total_documents=total_documents,
            total_chunks=total_chunks,
            graph_entities=graph_stats['entity_count'],
            graph_relations=graph_stats['relation_count']
        )
    except Exception as e:
        logger.error(f'获取统计信息失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取统计信息失败: {str(e)}'
        )

@router.post('/clear', status_code=status.HTTP_204_NO_CONTENT)
async def clear_knowledge_base(
    current_user: User = Depends(get_current_active_user)
):
    """清空知识库（仅管理员）"""
    try:
        if not current_user.is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail='仅管理员可执行此操作'
            )
        
        # 清空向量数据库
        rag_service.clear_collection()
        
        # 清空知识图谱
        graphrag_service.clear_database()
        
        logger.info('知识库已清空')
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'清空知识库失败: {str(e)}')
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'清空知识库失败: {str(e)}'
        )