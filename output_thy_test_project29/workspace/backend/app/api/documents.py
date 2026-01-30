from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import List, Optional
from app.services.llm.chat_engine import DocumentProcessor
from app.models.database import get_db, Document, DocumentChunk
from sqlalchemy.orm import Session
import os
import aiofiles
from pathlib import Path

router = APIRouter(prefix='/documents', tags=['documents'])

class DocumentInfo(BaseModel):
    id: int
    filename: str
    status: str
    chunk_count: int
    created_at: str

class DocumentResponse(BaseModel):
    id: int
    filename: str
    status: str
    chunk_count: int
    error_message: Optional[str] = None

# 全局文档处理器
document_processor = DocumentProcessor()

UPLOAD_DIR = Path('./uploads')
UPLOAD_DIR.mkdir(exist_ok=True)

@router.post('/upload', response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """上传并处理文档"""
    
    # 验证文件类型
    if not file.filename:
        raise HTTPException(status_code=400, detail='文件名不能为空')
    
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in {'.pdf', '.docx', '.txt', '.md'}:
        raise HTTPException(status_code=400, detail='不支持的文件类型')
    
    # 保存文件
    file_path = UPLOAD_DIR / f'{int(time.time())}_{file.filename}'
    
    try:
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)
        
        # 读取文件内容
        if file_ext == '.txt' or file_ext == '.md':
            text_content = content.decode('utf-8')
        elif file_ext == '.pdf':
            import PyPDF2
            text_content = ''
            pdf_reader = PyPDF2.PdfReader(file_path)
            for page in pdf_reader.pages:
                text_content += page.extract_text()
        elif file_ext == '.docx':
            import docx
            doc = docx.Document(file_path)
            text_content = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
        else:
            text_content = content.decode('utf-8', errors='ignore')
        
        # 创建数据库记录
        doc_record = Document(
            filename=file_path.name,
            original_filename=file.filename,
            file_path=str(file_path),
            file_size=len(content),
            mime_type=file.content_type,
            uploader_id=1,  # 默认用户
            status='processing'
        )
        db.add(doc_record)
        db.commit()
        db.refresh(doc_record)
        
        # 处理文档（RAG + GraphRAG）
        result = document_processor.process_document(
            text_content,
            file.filename,
            {'document_id': doc_record.id, 'file_type': file_ext}
        )
        
        # 更新数据库记录
        doc_record.status = 'completed' if result['status'] == 'success' else 'failed'
        doc_record.chunk_count = result['chunks_created']
        doc_record.error_message = result.get('error')
        
        db.commit()
        db.refresh(doc_record)
        
        return DocumentResponse(
            id=doc_record.id,
            filename=doc_record.original_filename,
            status=doc_record.status,
            chunk_count=doc_record.chunk_count,
            error_message=doc_record.error_message
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'文档处理失败: {str(e)}')

@router.get('/', response_model=List[DocumentInfo])
async def list_documents(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """获取文档列表"""
    documents = db.query(Document).order_by(
        Document.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    return [
        DocumentInfo(
            id=doc.id,
            filename=doc.original_filename,
            status=doc.status,
            chunk_count=doc.chunk_count,
            created_at=doc.created_at.isoformat()
        )
        for doc in documents
    ]

@router.get('/{document_id}')
async def get_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """获取文档详情"""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail='文档不存在')
    
    # 获取文档分块
    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).order_by(DocumentChunk.chunk_index).all()
    
    return {
        'id': document.id,
        'filename': document.original_filename,
        'status': document.status,
        'chunk_count': document.chunk_count,
        'file_size': document.file_size,
        'created_at': document.created_at.isoformat(),
        'chunks': [
            {
                'id': chunk.id,
                'chunk_index': chunk.chunk_index,
                'content': chunk.content[:200] + '...',  # 预览
                'metadata': chunk.metadata
            }
            for chunk in chunks[:10]  # 只返回前10个分块
        ]
    }

@router.delete('/{document_id}')
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """删除文档"""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail='文档不存在')
    
    # 删除文件
    try:
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
    except Exception as e:
        pass  # 文件删除失败不影响数据库记录删除
    
    # 从向量数据库和知识图谱中删除
    document_processor.delete_document(str(document_id))
    
    # 删除数据库记录
    db.delete(document)
    db.commit()
    
    return {'message': '文档已删除'}

@router.post('/{document_id}/reindex')
async def reindex_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """重新索引文档"""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(status_code=404, detail='文档不存在')
    
    # 读取文件内容
    try:
        with open(document.file_path, 'r', encoding='utf-8') as f:
            text_content = f.read()
        
        # 重新处理
        document_processor.delete_document(str(document_id))
        
        result = document_processor.process_document(
            text_content,
            document.original_filename,
            {'document_id': document.id, 'reindexed': True}
        )
        
        # 更新数据库
        document.status = 'completed' if result['status'] == 'success' else 'failed'
        document.chunk_count = result['chunks_created']
        
        db.commit()
        
        return {'message': '文档重新索引完成', 'result': result}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'重新索引失败: {str(e)}')

import time