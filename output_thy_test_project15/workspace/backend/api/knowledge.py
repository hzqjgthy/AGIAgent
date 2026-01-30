'''
知识库管理API路由
'''
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional
from loguru import logger
import os
import uuid
from pathlib import Path

from database import get_db
from models import User, KnowledgeBase, Document
from schemas import KnowledgeBaseCreate, KnowledgeBaseResponse, DocumentResponse, SearchRequest, SearchResult, ResponseModel
from api.auth import get_current_active_user

router = APIRouter()

# 获取全局服务实例
rag_service = None
graphrag_service = None

async def get_services():
    '''获取服务实例'''
    global rag_service, graphrag_service
    if rag_service is None or graphrag_service is None:
        from main import rag_service as rag, graphrag_service as graph
        rag_service = rag
        graphrag_service = graph
    return rag_service, graphrag_service

@router.post('/knowledge-bases', response_model=KnowledgeBaseResponse, status_code=status.HTTP_201_CREATED)
async def create_knowledge_base(
    kb: KnowledgeBaseCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''创建知识库'''
    new_kb = KnowledgeBase(
        name=kb.name,
        description=kb.description,
        category=kb.category,
        created_by=current_user.id
    )
    
    db.add(new_kb)
    db.commit()
    db.refresh(new_kb)
    
    # 创建向量数据库集合
    rag, _ = await get_services()
    await rag.create_collection(f'kb_{new_kb.id}')
    
    logger.info(f'用户 {current_user.username} 创建知识库: {new_kb.name}')
    return new_kb

@router.get('/knowledge-bases', response_model=List[KnowledgeBaseResponse])
async def get_knowledge_bases(
    skip: int = 0,
    limit: int = 20,
    category: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''获取知识库列表'''
    query = db.query(KnowledgeBase).filter(KnowledgeBase.is_active == True)
    
    if category:
        query = query.filter(KnowledgeBase.category == category)
    
    knowledge_bases = query.order_by(KnowledgeBase.created_at.desc()).offset(skip).limit(limit).all()
    
    # 添加文档计数
    for kb in knowledge_bases:
        kb.document_count = db.query(Document).filter(
            Document.knowledge_base_id == kb.id,
            Document.is_active == True
        ).count()
    
    return knowledge_bases

@router.get('/knowledge-bases/{kb_id}', response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''获取知识库详情'''
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == kb_id,
        KnowledgeBase.is_active == True
    ).first()
    
    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='知识库不存在'
        )
    
    kb.document_count = db.query(Document).filter(
        Document.knowledge_base_id == kb_id,
        Document.is_active == True
    ).count()
    
    return kb

@router.post('/knowledge-bases/{kb_id}/documents', response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    kb_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''上传文档到知识库'''
    # 验证知识库存在
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == kb_id,
        KnowledgeBase.is_active == True
    ).first()
    
    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='知识库不存在'
        )
    
    # 验证文件类型
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ['.pdf', '.txt', '.docx', '.md']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='不支持的文件类型'
        )
    
    # 保存文件
    upload_dir = f'./uploads/kb_{kb_id}'
    os.makedirs(upload_dir, exist_ok=True)
    
    file_path = os.path.join(upload_dir, f'{uuid.uuid4()}{file_ext}')
    
    with open(file_path, 'wb') as f:
        content = await file.read()
        f.write(content)
    
    try:
        # 处理文档
        rag, graph = await get_services()
        
        # 加载和分割文档
        chunks = await rag.load_document(file_path, kb_id)
        
        # 添加到向量数据库
        await rag.add_documents(chunks, f'kb_{kb_id}')
        
        # 构建知识图谱
        try:
            full_text = '\n'.join([chunk.page_content for chunk in chunks])
            await graph.build_graph_from_text(full_text, kb_id)
        except Exception as e:
            logger.warning(f'构建知识图谱失败: {str(e)}')
        
        # 保存文档记录
        new_document = Document(
            knowledge_base_id=kb_id,
            title=file.filename,
            content=chunks[0].page_content if chunks else '',
            file_type=file_ext,
            file_size=len(content),
            chunk_count=len(chunks)
        )
        
        db.add(new_document)
        db.commit()
        db.refresh(new_document)
        
        logger.info(f'文档 {file.filename} 上传成功到知识库 {kb_id}')
        return new_document
        
    except Exception as e:
        logger.error(f'文档处理失败: {str(e)}')
        # 清理文件
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'文档处理失败: {str(e)}'
        )

@router.get('/knowledge-bases/{kb_id}/documents', response_model=List[DocumentResponse])
async def get_documents(
    kb_id: int,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''获取知识库文档列表'''
    documents = db.query(Document).filter(
        Document.knowledge_base_id == kb_id,
        Document.is_active == True
    ).order_by(Document.uploaded_at.desc()).offset(skip).limit(limit).all()
    
    return documents

@router.delete('/knowledge-bases/{kb_id}')
async def delete_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    '''删除知识库'''
    kb = db.query(KnowledgeBase).filter(
        KnowledgeBase.id == kb_id
    ).first()
    
    if not kb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='知识库不存在'
        )
    
    # 软删除
    kb.is_active = False
    
    # 删除相关文档
    db.query(Document).filter(Document.knowledge_base_id == kb_id).update({'is_active': False})
    
    db.commit()
    
    logger.info(f'知识库 {kb_id} 已删除')
    return {'message': '知识库已删除'}

@router.post('/search', response_model=List[SearchResult])
async def search_knowledge(
    request: SearchRequest,
    current_user: User = Depends(get_current_active_user)
):
    '''搜索知识库'''
    rag, _ = await get_services()
    
    if request.knowledge_base_id:
        collection_name = f'kb_{request.knowledge_base_id}'
        results = await rag.search(request.query, collection_name, top_k=request.top_k)
    else:
        # 搜索所有知识库
        results = []
        # 这里可以扩展为搜索多个知识库
        
    return results