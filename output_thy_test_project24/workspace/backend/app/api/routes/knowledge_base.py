"""
知识库管理API路由
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
import os
import aiofiles
from pathlib import Path

from app.db.database import get_db
from app.models.models import KnowledgeBase, Document, User
from app.services.rag.rag_service import rag_service
from app.services.graph.graphrag_service import graphrag_service
from app.core.config import settings

router = APIRouter(prefix='/api/knowledge', tags=['知识库管理'])


class KnowledgeBaseCreate(BaseModel):
    """知识库创建模型"""
    name: str
    description: str = None
    owner_id: int


class KnowledgeBaseUpdate(BaseModel):
    """知识库更新模型"""
    name: str = None
    description: str = None
    is_active: bool = None


@router.post('/bases')
async def create_knowledge_base(
    kb: KnowledgeBaseCreate,
    db: Session = Depends(get_db)
):
    """创建知识库"""
    try:
        knowledge_base = KnowledgeBase(
            name=kb.name,
            description=kb.description,
            owner_id=kb.owner_id
        )
        db.add(knowledge_base)
        db.commit()
        db.refresh(knowledge_base)
        return knowledge_base
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f'创建知识库失败: {str(e)}')


@router.get('/bases')
async def get_knowledge_bases(
    owner_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """获取知识库列表"""
    query = db.query(KnowledgeBase)
    if owner_id:
        query = query.filter(KnowledgeBase.owner_id == owner_id)
    return query.all()


@router.get('/bases/{kb_id}')
async def get_knowledge_base(
    kb_id: int,
    db: Session = Depends(get_db)
):
    """获取知识库详情"""
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
    if not kb:
        raise HTTPException(status_code=404, detail='知识库不存在')
    return kb


@router.put('/bases/{kb_id}')
async def update_knowledge_base(
    kb_id: int,
    kb_update: KnowledgeBaseUpdate,
    db: Session = Depends(get_db)
):
    """更新知识库"""
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
    if not kb:
        raise HTTPException(status_code=404, detail='知识库不存在')
    
    for field, value in kb_update.dict(exclude_unset=True).items():
        setattr(kb, field, value)
    
    db.commit()
    db.refresh(kb)
    return kb


@router.delete('/bases/{kb_id}')
async def delete_knowledge_base(
    kb_id: int,
    db: Session = Depends(get_db)
):
    """删除知识库"""
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
    if not kb:
        raise HTTPException(status_code=404, detail='知识库不存在')
    
    db.delete(kb)
    db.commit()
    return {'message': '知识库删除成功'}


@router.post('/bases/{kb_id}/documents')
async def upload_document(
    kb_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """上传文档到知识库"""
    try:
        # 验证知识库存在
        kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
        if not kb:
            raise HTTPException(status_code=404, detail='知识库不存在')
        
        # 验证文件类型
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f'不支持的文件类型，允许的类型: {settings.ALLOWED_EXTENSIONS}'
            )
        
        # 创建上传目录
        upload_dir = Path(settings.UPLOAD_DIR) / f'kb_{kb_id}'
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存文件
        file_path = upload_dir / file.filename
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        # 创建文档记录
        document = Document(
            knowledge_base_id=kb_id,
            title=file.filename,
            file_path=str(file_path),
            file_type=file_ext,
            file_size=len(content),
            status='processing'
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # 异步处理文档
        # 这里应该使用Celery任务，为了简化直接处理
        try:
            # 读取文件内容
            content = await _extract_text_content(file_path, file_ext)
            
            # 分块和嵌入
            chunks = _split_text(content)
            document.chunk_count = len(chunks)
            
            # 添加到向量数据库
            docs_for_vector = []
            for i, chunk in enumerate(chunks):
                docs_for_vector.append({
                    'id': f'{document.id}_{i}',
                    'content': chunk,
                    'metadata': {
                        'source': file.filename,
                        'chunk_index': i,
                        'document_id': document.id
                    }
                })
            
            rag_service.add_documents(docs_for_vector, kb_id)
            
            # 构建知识图谱
            if settings.GRAPH_ENABLED:
                graphrag_service.build_graph_from_text(content, str(document.id))
            
            # 更新文档状态
            document.content = content
            document.status = 'completed'
            db.commit()
            db.refresh(document)
            
        except Exception as e:
            document.status = 'failed'
            document.error_message = str(e)
            db.commit()
            raise HTTPException(status_code=500, detail=f'文档处理失败: {str(e)}')
        
        return document
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'文档上传失败: {str(e)}')


async def _extract_text_content(file_path: Path, file_ext: str) -> str:
    """从文件中提取文本内容"""
    import PyPDF2
    import docx
    
    async with aiofiles.open(file_path, 'rb') as f:
        if file_ext == '.pdf':
            pdf_reader = PyPDF2.PdfReader(f)
            content = ''
            for page in pdf_reader.pages:
                content += page.extract_text() + '\n'
            return content
        elif file_ext == '.docx':
            doc = docx.Document(await f.read())
            return '\n'.join([para.text for para in doc.paragraphs])
        elif file_ext in ['.txt', '.md']:
            return await f.read()
        else:
            return ''


def _split_text(text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
    """分割文本为块"""
    chunk_size = chunk_size or settings.CHUNK_SIZE
    overlap = overlap or settings.CHUNK_OVERLAP
    
    chunks = []
    start = 0
    text_length = len(text)
    
    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
    
    return chunks


@router.get('/bases/{kb_id}/documents')
async def get_documents(
    kb_id: int,
    db: Session = Depends(get_db)
):
    """获取知识库的文档列表"""
    documents = db.query(Document).filter(
        Document.knowledge_base_id == kb_id
    ).order_by(Document.created_at.desc()).all()
    return documents


@router.get('/documents/{doc_id}')
async def get_document(
    doc_id: int,
    db: Session = Depends(get_db)
):
    """获取文档详情"""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail='文档不存在')
    return doc


@router.delete('/documents/{doc_id}')
async def delete_document(
    doc_id: int,
    db: Session = Depends(get_db)
):
    """删除文档"""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail='文档不存在')
    
    # 从向量数据库删除
    try:
        rag_service.delete_documents([f'{doc.knowledge_base_id}_{doc.id}'])
    except Exception as e:
        print(f'从向量数据库删除失败: {str(e)}')
    
    # 删除文件
    if doc.file_path:
        try:
            Path(doc.file_path).unlink(missing_ok=True)
        except Exception as e:
            print(f'删除文件失败: {str(e)}')
    
    db.delete(doc)
    db.commit()
    return {'message': '文档删除成功'}


@router.get('/stats')
async def get_stats(
    db: Session = Depends(get_db)
):
    """获取知识库统计信息"""
    kb_count = db.query(KnowledgeBase).count()
    doc_count = db.query(Document).count()
    
    rag_stats = rag_service.get_collection_stats()
    graph_stats = graphrag_service.get_graph_stats()
    
    return {
        'knowledge_bases': kb_count,
        'documents': doc_count,
        'vector_db': rag_stats,
        'graph_db': graph_stats
    }