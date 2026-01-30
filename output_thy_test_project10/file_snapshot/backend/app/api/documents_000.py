from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import os
import aiofiles
from pathlib import Path
from datetime import datetime
from app.models.database import get_db, User, Document
from app.models.schemas import DocumentResponse, DocumentListResponse
from app.utils.auth import get_current_active_user
from app.services.rag.vector_rag import vector_rag_service
from app.services.graphrag.graph_rag import graph_rag_service
from app.core.config import settings
import pypdf
from docx import Document as DocxDocument

router = APIRouter()

# 支持的文件类型
SUPPORTED_FILE_TYPES = {
    'application/pdf': '.pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': '.docx',
    'text/plain': '.txt',
    'text/markdown': '.md'
}

# 分块大小
CHUNK_SIZE = settings.CHUNK_SIZE
CHUNK_OVERLAP = settings.CHUNK_OVERLAP

def extract_text_from_pdf(file_path: str) -> str:
    """从PDF文件提取文本"""
    text = ''
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = pypdf.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text() + '\n'
    except Exception as e:
        raise Exception(f'PDF解析失败: {str(e)}')
    return text

def extract_text_from_docx(file_path: str) -> str:
    """从DOCX文件提取文本"""
    try:
        doc = DocxDocument(file_path)
        text = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
    except Exception as e:
        raise Exception(f'DOCX解析失败: {str(e)}')
    return text

def extract_text_from_txt(file_path: str) -> str:
    """从TXT文件提取文本"""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            text = file.read()
    except UnicodeDecodeError:
        with open(file_path, 'r', encoding='gbk') as file:
            text = file.read()
    except Exception as e:
        raise Exception(f'TXT解析失败: {str(e)}')
    return text

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> List[str]:
    """将文本分割成块"""
    chunks = []
    start = 0
    text_length = len(text)
    
    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
    
    return chunks

async def process_document(document: Document, file_path: str, db: Session):
    """处理文档：提取文本、分块、索引到向量数据库和知识图谱"""
    try:
        # 根据文件类型提取文本
        file_ext = Path(file_path).suffix.lower()
        
        if file_ext == '.pdf':
            text = extract_text_from_pdf(file_path)
        elif file_ext == '.docx':
            text = extract_text_from_docx(file_path)
        elif file_ext in ['.txt', '.md']:
            text = extract_text_from_txt(file_path)
        else:
            raise Exception(f'不支持的文件类型: {file_ext}')
        
        if not text.strip():
            raise Exception('文件内容为空')
        
        # 分块
        chunks = chunk_text(text)
        document.chunk_count = len(chunks)
        
        # 准备向量数据库文档
        vector_docs = []
        for idx, chunk in enumerate(chunks):
            vector_docs.append({
                'content': chunk,
                'metadata': {
                    'filename': document.original_filename,
                    'chunk_index': idx,
                    'total_chunks': len(chunks)
                },
                'doc_id': str(document.id)
            })
        
        # 添加到向量数据库
        vector_ids = vector_rag_service.add_documents(vector_docs)
        
        # 添加到知识图谱
        full_text = ' '.join(chunks)
        graph_success = graph_rag_service.add_document(
            doc_id=str(document.id),
            content=full_text,
            metadata={
                'filename': document.original_filename,
                'chunk_count': len(chunks),
                'uploaded_at': document.created_at.isoformat()
            }
        )
        
        # 更新文档状态
        document.status = 'indexed'
        db.commit()
        
        return True
        
    except Exception as e:
        document.status = 'error'
        document.error_message = str(e)
        db.commit()
        return False

@router.post('/upload', response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """上传文档到知识库"""
    # 验证文件类型
    if file.content_type not in SUPPORTED_FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'不支持的文件类型。支持的类型: {list(SUPPORTED_FILE_TYPES.keys())}'
        )
    
    # 验证文件大小
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f'文件过大。最大支持 {settings.MAX_UPLOAD_SIZE // (1024*1024)}MB'
        )
    
    # 创建上传目录
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # 生成唯一文件名
    file_ext = SUPPORTED_FILE_TYPES[file.content_type]
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
    filename = f'{timestamp}_{file.filename}'
    file_path = upload_dir / filename
    
    # 保存文件
    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(content)
    
    # 创建文档记录
    document = Document(
        filename=filename,
        original_filename=file.filename,
        file_path=str(file_path),
        file_size=len(content),
        file_type=file.content_type,
        uploader_id=current_user.id,
        status='processing'
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # 异步处理文档
    import asyncio
    asyncio.create_task(process_document(document, str(file_path), db))
    
    return document

@router.get('/documents', response_model=DocumentListResponse)
async def get_documents(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取文档列表"""
    # 管理员可以看到所有文档，普通用户只能看到自己的
    if current_user.is_admin:
        total = db.query(Document).count()
        documents = db.query(Document).order_by(
            Document.created_at.desc()
        ).offset(skip).limit(limit).all()
    else:
        total = db.query(Document).filter(
            Document.uploader_id == current_user.id
        ).count()
        documents = db.query(Document).filter(
            Document.uploader_id == current_user.id
        ).order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
    
    return DocumentListResponse(
        documents=documents,
        total=total,
        page=skip // limit + 1,
        page_size=limit
    )

@router.get('/documents/{document_id}', response_model=DocumentResponse)
async def get_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """获取特定文档信息"""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 权限检查
    if not current_user.is_admin and document.uploader_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权访问此文档'
        )
    
    return document

@router.delete('/documents/{document_id}')
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """删除文档"""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 权限检查
    if not current_user.is_admin and document.uploader_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权删除此文档'
        )
    
    # 从向量数据库删除
    vector_rag_service.delete_document(str(document_id))
    
    # 从知识图谱删除
    graph_rag_service.delete_document(str(document_id))
    
    # 删除文件
    try:
        os.remove(document.file_path)
    except:
        pass
    
    # 删除数据库记录
    db.delete(document)
    db.commit()
    
    return {'message': '文档已删除'}

@router.post('/documents/{document_id}/reprocess')
async def reprocess_document(
    document_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """重新处理文档"""
    document = db.query(Document).filter(Document.id == document_id).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    # 权限检查
    if not current_user.is_admin and document.uploader_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='无权操作此文档'
        )
    
    # 重置状态
    document.status = 'processing'
    db.commit()
    
    # 异步重新处理
    import asyncio
    asyncio.create_task(process_document(document, document.file_path, db))
    
    return {'message': '文档重新处理中'}