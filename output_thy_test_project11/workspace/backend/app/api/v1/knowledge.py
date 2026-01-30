from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import hashlib
from datetime import datetime

from backend.app.models.database import get_db
from backend.app.models.models import User, Document, DocumentChunk
from backend.app.services.rag.rag_service import rag_service
from backend.app.services.graph.graphrag_service import graphrag_service
from backend.app.core.config import settings
from pydantic import BaseModel, Field

router = APIRouter()

# Pydantic模型
class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    file_size: int
    status: str
    chunk_count: int
    created_at: datetime

class KnowledgeSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    use_graph: bool = True
    k: int = Field(5, ge=1, le=20)

class GraphStatsResponse(BaseModel):
    total_nodes: int
    total_edges: int
    node_types: dict
    relation_types: dict

@router.post('/upload', response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """上传文档到知识库"""
    try:
        # 检查文件大小
        content = await file.read()
        file_size = len(content)
        
        if file_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(status_code=400, detail='文件大小超过限制')
        
        # 计算文件hash
        file_hash = hashlib.sha256(content).hexdigest()
        
        # 检查是否已存在
        existing = db.query(Document).filter(
            Document.content_hash == file_hash,
            Document.uploader_id == current_user.id
        ).first()
        
        if existing:
            raise HTTPException(status_code=400, detail='文档已存在')
        
        # 保存文件
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        file_path = os.path.join(settings.UPLOAD_DIR, f'{file_hash}_{file.filename}')
        
        with open(file_path, 'wb') as f:
            f.write(content)
        
        # 创建文档记录
        document = Document(
            filename=file.filename,
            file_path=file_path,
            file_type=file.content_type or 'unknown',
            file_size=file_size,
            content_hash=file_hash,
            uploader_id=current_user.id,
            status='processing'
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # 异步处理文档
        await process_document(document.id, file_path, file.filename, db)
        
        return document
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'上传失败: {str(e)}')

async def process_document(document_id: int, file_path: str, filename: str, db: Session):
    """处理文档：提取文本、分割、向量化"""
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            return
        
        # 提取文本（简化版）
        text = await extract_text_from_file(file_path)
        
        if not text:
            document.status = 'failed'
            db.commit()
            return
        
        # 分割文本
        chunks = []
        chunk_size = 500
        overlap = 50
        
        for i in range(0, len(text), chunk_size - overlap):
            chunk_text = text[i:i + chunk_size]
            if chunk_text:
                chunks.append(chunk_text)
        
        # 添加到向量数据库
        metadatas = [{
            'document_id': document_id,
            'filename': filename,
            'chunk_index': i
        } for i in range(len(chunks))]
        
        vector_ids = await rag_service.add_documents(chunks, metadatas)
        
        # 保存chunk记录
        for i, (chunk_text, vector_id) in enumerate(zip(chunks, vector_ids)):
            chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=i,
                content=chunk_text,
                vector_id=vector_id
            )
            db.add(chunk)
        
        # 提取实体和关系
        entities_relations = await graphrag_service.extract_entities_and_relations(text)
        
        # 添加到知识图谱
        for entity in entities_relations.get('entities', []):
            await graphrag_service.add_entity(
                entity['name'],
                entity['type'],
                entity.get('description', '')
            )
        
        for relation in entities_relations.get('relations', []):
            await graphrag_service.add_relation(
                relation['source'],
                relation['target'],
                relation['type'],
                relation.get('weight', 1.0)
            )
        
        # 更新文档状态
        document.status = 'completed'
        document.chunk_count = len(chunks)
        db.commit()
        
    except Exception as e:
        document.status = 'failed'
        db.commit()
        print(f'处理文档失败: {str(e)}')

async def extract_text_from_file(file_path: str) -> str:
    """从文件中提取文本"""
    try:
        # 根据文件类型提取文本
        if file_path.endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        elif file_path.endswith('.pdf'):
            # 这里简化处理，实际应该使用PyPDF2等库
            return 'PDF文档内容（需要安装PyPDF2）'
        elif file_path.endswith('.docx'):
            return 'Word文档内容（需要安装python-docx）'
        else:
            return '不支持的文件格式'
    except Exception as e:
        print(f'提取文本失败: {str(e)}')
        return ''

@router.get('/documents', response_model=List[DocumentResponse])
async def get_documents(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取知识库中的文档列表"""
    documents = db.query(Document).filter(
        Document.uploader_id == current_user.id
    ).order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
    return documents

@router.delete('/documents/{document_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除文档"""
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.uploader_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(status_code=404, detail='文档不存在')
    
    # 删除文件
    try:
        if os.path.exists(document.file_path):
            os.remove(document.file_path)
    except:
        pass
    
    # 从向量数据库删除
    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).all()
    
    vector_ids = [chunk.vector_id for chunk in chunks if chunk.vector_id]
    if vector_ids:
        await rag_service.delete_documents(vector_ids)
    
    # 删除数据库记录
    db.delete(document)
    db.commit()
    
    return None

@router.post('/search')
async def search_knowledge(
    request: KnowledgeSearchRequest,
    current_user: User = Depends(get_current_user)
):
    """搜索知识库"""
    try:
        if request.use_graph:
            # 混合搜索
            rag_results = await rag_service.similarity_search_with_score(
                request.query,
                k=request.k
            )
            results = await graphrag_service.hybrid_search(
                request.query,
                rag_results
            )
        else:
            # 仅RAG搜索
            results = await rag_service.similarity_search_with_score(
                request.query,
                k=request.k
            )
        
        return {
            'query': request.query,
            'results': results,
            'total': len(results)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'搜索失败: {str(e)}')

@router.get('/graph/stats', response_model=GraphStatsResponse)
async def get_graph_statistics():
    """获取知识图谱统计信息"""
    try:
        stats = await graphrag_service.get_graph_statistics()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'获取统计信息失败: {str(e)}')

@router.get('/graph/search')
async def search_graph(
    entity: str,
    depth: int = 2
):
    """在知识图谱中搜索"""
    try:
        results = await graphrag_service.graph_search(entity, depth)
        return {
            'entity': entity,
            'results': results,
            'total': len(results)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'图谱搜索失败: {str(e)}')

@router.get('/graph/subgraph')
async def get_subgraph(
    entity: str,
    radius: int = 2
):
    """获取子图用于可视化"""
    try:
        subgraph = await graphrag_service.get_subgraph(entity, radius)
        return subgraph
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'获取子图失败: {str(e)}')

# 依赖项
async def get_current_user():
    """获取当前用户（简化版）"""
    return User(id=1, username='demo', email='demo@example.com')