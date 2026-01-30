from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models.document import Document
from core.document_processor import document_processor
from core.rag.retriever import vector_retriever
from core.graphrag.entity_extractor import entity_extractor
from core.graphrag.neo4j_manager import neo4j_manager
from loguru import logger
import os

router = APIRouter()

@router.post('/upload')
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    '''上传文档'''
    try:
        # 读取文件内容
        content = await file.read()
        
        # 保存文件
        file_path = await document_processor.save_file(content, file.filename)
        
        # 处理文档
        result = await document_processor.process_document(file_path, file.filename)
        
        if not result['success']:
            raise HTTPException(status_code=400, detail=result['error'])
        
        # 创建数据库记录
        doc_record = Document(
            filename=file.filename,
            file_path=file_path,
            file_type=result['file_type'],
            file_size=len(content),
            content=result['text'],
            status='processing'
        )
        db.add(doc_record)
        db.commit()
        db.refresh(doc_record)
        
        # 异步处理：向量化和图谱构建
        # 这里简化为同步处理，实际项目中应该使用异步任务
        
        # 1. 分割文本并添加到向量数据库
        chunks = document_processor.create_chunks(result['text'])
        chunk_ids = await vector_retriever.add_documents(
            texts=chunks,
            metadatas=[{'source': file.filename, 'doc_id': str(doc_record.id)} for _ in chunks]
        )
        
        # 2. 构建知识图谱
        graph_data = await entity_extractor.build_knowledge_graph(result['text'], str(doc_record.id))
        
        # 添加实体到图数据库
        for entity in graph_data['entities']:
            await neo4j_manager.create_entity(
                entity_type=entity['type'],
                name=entity['name'],
                properties={'doc_id': str(doc_record.id)}
            )
        
        # 添加关系到图数据库
        for relation in graph_data['relations']:
            await neo4j_manager.create_relationship(
                from_entity=('Entity', relation['from']),
                to_entity=('Entity', relation['to']),
                relation_type=relation['type']
            )
        
        # 更新文档状态
        doc_record.chunk_count = len(chunks)
        doc_record.is_processed = True
        doc_record.status = 'completed'
        db.commit()
        
        logger.info(f'文档上传并处理成功: {file.filename}')
        
        return {
            'message': '文档上传成功',
            'document_id': doc_record.id,
            'filename': file.filename,
            'chunk_count': len(chunks),
            'entities_found': len(graph_data['entities']),
            'relations_found': len(graph_data['relations'])
        }
        
    except Exception as e:
        logger.error(f'文档上传失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/')
async def list_documents(db: Session = Depends(get_db)):
    '''获取文档列表'''
    try:
        documents = db.query(Document).order_by(Document.created_at.desc()).all()
        return {
            'total': len(documents),
            'documents': [
                {
                    'id': doc.id,
                    'filename': doc.filename,
                    'file_type': doc.file_type,
                    'chunk_count': doc.chunk_count,
                    'is_processed': doc.is_processed,
                    'status': doc.status,
                    'created_at': doc.created_at.isoformat()
                }
                for doc in documents
            ]
        }
    except Exception as e:
        logger.error(f'获取文档列表失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/{document_id}')
async def get_document(document_id: int, db: Session = Depends(get_db)):
    '''获取文档详情'''
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        
        if not doc:
            raise HTTPException(status_code=404, detail='文档不存在')
        
        return {
            'id': doc.id,
            'filename': doc.filename,
            'file_type': doc.file_type,
            'file_size': doc.file_size,
            'chunk_count': doc.chunk_count,
            'content': doc.content[:500] + '...' if len(doc.content) > 500 else doc.content,
            'is_processed': doc.is_processed,
            'status': doc.status,
            'created_at': doc.created_at.isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'获取文档详情失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.delete('/{document_id}')
async def delete_document(document_id: int, db: Session = Depends(get_db)):
    '''删除文档'''
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        
        if not doc:
            raise HTTPException(status_code=404, detail='文档不存在')
        
        # 删除文件
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
        
        # 从数据库删除
        db.delete(doc)
        db.commit()
        
        logger.info(f'文档删除成功: {doc.filename}')
        
        return {'message': '文档删除成功'}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f'删除文档失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))