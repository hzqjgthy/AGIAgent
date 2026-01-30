from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from datetime import datetime
import os
import uuid
from ..core.database import get_db
from ..models.user import User
from ..models.knowledge_base import KnowledgeBase, Document, DocumentChunk
from ..api.auth import get_current_user
from ..services.rag.rag_engine import RAGEngine
from ..services.graphrag.graph_engine import GraphRAGEngine
from ..core.config import settings

router = APIRouter(prefix='/knowledge', tags=['知识库管理'])

# 确保上传目录存在
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

@router.post('/bases')
async def create_knowledge_base(
    name: str,
    description: str = None,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    enable_graph: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''创建知识库'''
    knowledge_base = KnowledgeBase(
        name=name,
        description=description,
        owner_id=current_user.id,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        enable_graph=enable_graph,
        is_active=True
    )
    
    db.add(knowledge_base)
    db.commit()
    db.refresh(knowledge_base)
    
    return {
        'id': knowledge_base.id,
        'name': knowledge_base.name,
        'description': knowledge_base.description,
        'created_at': knowledge_base.created_at
    }

@router.get('/bases')
async def get_knowledge_bases(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''获取知识库列表'''
    bases = db.query(KnowledgeBase).filter(
        KnowledgeBase.owner_id == current_user.id
    ).order_by(KnowledgeBase.created_at.desc()).offset(skip).limit(limit).all()
    
    return {
        'knowledge_bases': [
            {
                'id': kb.id,
                'name': kb.name,
                'description': kb.description,
                'document_count': kb.document_count,
                'total_chunks': kb.total_chunks,
                'is_active': kb.is_active,
                'enable_graph': kb.enable_graph,
                'created_at': kb.created_at
            }
            for kb in bases
        ],
        'total': len(bases)
    }

@router.get('/bases/{kb_id}')
async def get_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''获取知识库详情'''
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == kb_id,
        KnowledgeBase.owner_id == current_user.id
    ).first()
    
    if not kb:
        raise HTTPException(status_code=404, detail='知识库不存在')
    
    # 获取文档列表
    documents = db.query(Document).filter(
        Document.knowledge_base_id == kb_id
    ).order_by(Document.created_at.desc()).limit(10).all()
    
    return {
        'id': kb.id,
        'name': kb.name,
        'description': kb.description,
        'document_count': kb.document_count,
        'total_chunks': kb.total_chunks,
        'is_active': kb.is_active,
        'enable_graph': kb.enable_graph,
        'chunk_size': kb.chunk_size,
        'chunk_overlap': kb.chunk_overlap,
        'created_at': kb.created_at,
        'documents': [
            {
                'id': doc.id,
                'title': doc.title,
                'filename': doc.filename,
                'status': doc.status,
                'chunk_count': doc.chunk_count,
                'created_at': doc.created_at
            }
            for doc in documents
        ]
    }

@router.delete('/bases/{kb_id}')
async def delete_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''删除知识库'''
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == kb_id,
        KnowledgeBase.owner_id == current_user.id
    ).first()
    
    if not kb:
        raise HTTPException(status_code=404, detail='知识库不存在')
    
    db.delete(kb)
    db.commit()
    
    return {'message': '知识库已删除'}

@router.post('/bases/{kb_id}/upload')
async def upload_document(
    kb_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''上传文档到知识库'''
    # 验证知识库
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == kb_id,
        KnowledgeBase.owner_id == current_user.id
    ).first()
    
    if not kb:
        raise HTTPException(status_code=404, detail='知识库不存在')
    
    # 检查文件类型
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f'不支持的文件类型。支持的类型: {", ".join(settings.ALLOWED_EXTENSIONS)}'
        )
    
    # 保存文件
    file_id = str(uuid.uuid4())
    file_path = os.path.join(settings.UPLOAD_DIR, f'{file_id}{file_ext}')
    
    try:
        with open(file_path, 'wb') as f:
            content = await file.read()
            f.write(content)
        
        file_size = len(content)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'文件保存失败: {str(e)}')
    
    # 创建文档记录
    document = Document(
        knowledge_base_id=kb_id,
        uploader_id=current_user.id,
        title=file.filename,
        filename=file.filename,
        file_path=file_path,
        file_size=file_size,
        file_type=file_ext,
        status='processing'
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # 异步处理文档
    # 这里应该使用Celery异步任务，简化起见直接处理
    try:
        process_document(document.id, kb_id, db)
    except Exception as e:
        document.status = 'failed'
        document.error_message = str(e)
        db.commit()
    
    return {
        'document_id': document.id,
        'filename': file.filename,
        'status': document.status
    }

def process_document(document_id: int, kb_id: int, db: Session):
    '''处理文档'''
    from langchain.docstore.document import Document as LangDocument
    from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader
    
    document = db.query(Document).filter(Document.id == document_id).first()
    kb = db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
    
    if not document or not kb:
        return
    
    try:
        # 根据文件类型选择加载器
        file_ext = document.file_type
        
        if file_ext == '.pdf':
            loader = PyPDFLoader(document.file_path)
        elif file_ext in ['.txt', '.md']:
            loader = TextLoader(document.file_path, encoding='utf-8')
        elif file_ext == '.docx':
            loader = Docx2txtLoader(document.file_path)
        else:
            raise ValueError(f'不支持的文件类型: {file_ext}')
        
        # 加载文档
        docs = loader.load()
        
        # 分割文档
        rag_engine = RAGEngine()
        text_splitter = rag_engine.text_splitter
        chunks = text_splitter.split_documents(docs)
        
        # 创建文档块记录
        chunk_objs = []
        for i, chunk in enumerate(chunks):
            chunk_obj = DocumentChunk(
                document_id=document_id,
                content=chunk.page_content,
                chunk_index=i,
                metadata=chunk.metadata
            )
            chunk_objs.append(chunk_obj)
        
        db.bulk_save_objects(chunk_objs)
        
        # 向量化
        if chunks:
            vector_store = rag_engine.create_vector_store(
                documents=chunks,
                persist_directory=f'./chroma_db/kb_{kb_id}',
                collection_name=f'doc_{document_id}'
            )
            document.vectorized = True
        
        # GraphRAG处理
        if kb.enable_graph:
            graph_engine = GraphRAGEngine()
            all_text = ' '.join([chunk.page_content for chunk in chunks])
            
            entities = graph_engine.extract_entities(all_text[:5000])
            relationships = graph_engine.extract_relationships(all_text[:5000], entities)
            
            if entities or relationships:
                graph_engine.create_graph(entities, relationships, f'kb_{kb_id}')
                document.entities_extracted = len(entities)
                document.relationships_extracted = len(relationships)
        
        # 更新文档状态
        document.status = 'completed'
        document.chunk_count = len(chunks)
        document.word_count = sum(len(chunk.page_content) for chunk in chunks)
        
        # 更新知识库统计
        kb.document_count += 1
        kb.total_chunks += len(chunks)
        
        db.commit()
        
    except Exception as e:
        document.status = 'failed'
        document.error_message = str(e)
        db.commit()
        raise

@router.get('/bases/{kb_id}/documents')
async def get_documents(
    kb_id: int,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''获取知识库的文档列表'''
    documents = db.query(Document).filter(
        Document.knowledge_base_id == kb_id
    ).order_by(Document.created_at.desc()).offset(skip).limit(limit).all()
    
    return {
        'documents': [
            {
                'id': doc.id,
                'title': doc.title,
                'filename': doc.filename,
                'file_type': doc.file_type,
                'file_size': doc.file_size,
                'status': doc.status,
                'chunk_count': doc.chunk_count,
                'word_count': doc.word_count,
                'vectorized': doc.vectorized,
                'entities_extracted': doc.entities_extracted,
                'relationships_extracted': doc.relationships_extracted,
                'created_at': doc.created_at
            }
            for doc in documents
        ],
        'total': len(documents)
    }

@router.delete('/documents/{doc_id}')
async def delete_document(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''删除文档'''
    document = db.query(Document).filter(
        Document.id == doc_id
    ).first()
    
    if not document:
        raise HTTPException(status_code=404, detail='文档不存在')
    
    # 删除文件
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    # 更新知识库统计
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == document.knowledge_base_id
    ).first()
    
    if kb:
        kb.document_count -= 1
        kb.total_chunks -= document.chunk_count or 0
    
    db.delete(document)
    db.commit()
    
    return {'message': '文档已删除'}

@router.post('/bases/{kb_id}/search')
async def search_knowledge_base(
    kb_id: int,
    query: str,
    k: int = 5,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    '''在知识库中搜索'''
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == kb_id,
        KnowledgeBase.owner_id == current_user.id
    ).first()
    
    if not kb:
        raise HTTPException(status_code=404, detail='知识库不存在')
    
    try:
        # 向量搜索
        rag_engine = RAGEngine()
        rag_engine.load_vector_store(
            persist_directory=f'./chroma_db/kb_{kb_id}',
            vector_store_type='chroma'
        )
        
        results = rag_engine.similarity_search(query, k=k)
        
        # GraphRAG搜索
        graph_results = []
        if kb.enable_graph:
            graph_engine = GraphRAGEngine()
            graph_results = graph_engine.graph_search(query, f'kb_{kb_id}')
        
        return {
            'query': query,
            'vector_results': [
                {
                    'content': doc.page_content,
                    'metadata': doc.metadata
                }
                for doc in results
            ],
            'graph_results': graph_results,
            'total_results': len(results) + len(graph_results)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'搜索失败: {str(e)}')