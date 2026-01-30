from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from database import get_db
from models import DocumentChunk
from utils import get_chroma_client, chunk_document, get_text_embedding, compute_text_hash
from config import settings

router = APIRouter()


@router.get('/{document_id}/chunks')
async def get_document_chunks(
    document_id: int,
    db: Session = Depends(get_db)
):
    """获取文档的所有分块"""
    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).order_by(DocumentChunk.chunk_index).all()
    
    return {
        'document_id': document_id,
        'chunk_count': len(chunks),
        'chunks': [
            {
                'chunk_index': chunk.chunk_index,
                'content': chunk.content,
                'embedding_id': chunk.embedding_id,
                'metadata': chunk.metadata
            }
            for chunk in chunks
        ]
    }


@router.post('/{document_id}/reprocess')
async def reprocess_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """重新处理文档（重新分块和向量化）"""
    try:
        # 获取现有的分块
        existing_chunks = db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).all()
        
        if not existing_chunks:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='文档不存在'
            )
        
        # 获取原始内容（从第一个分块或从外部API）
        # 这里简化处理，假设内容已经存在
        content = ' '.join([chunk.content for chunk in existing_chunks])
        
        # 删除旧的分块和向量
        client = get_chroma_client()
        collection = client.get_or_create_collection(
            name=settings.CHROMADB_COLLECTION
        )
        
        # 删除向量
        chunk_ids = [chunk.embedding_id for chunk in existing_chunks if chunk.embedding_id]
        if chunk_ids:
            collection.delete(ids=chunk_ids)
        
        # 删除数据库记录
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete()
        db.commit()
        
        # 重新分块和向量化
        chunks = chunk_document(content)
        
        processed_chunks = []
        chunk_embeddings = []
        chunk_ids = []
        chunk_metadatas = []
        
        for idx, chunk in enumerate(chunks):
            # 生成嵌入
            embedding = get_text_embedding(chunk)
            
            # 生成唯一ID
            chunk_id = f'doc_{document_id}_chunk_{idx}_{compute_text_hash(chunk[:100])}'
            
            # 准备元数据
            chunk_metadata = existing_chunks[0].metadata if existing_chunks else {}
            chunk_metadata.update({'chunk_index': idx})
            
            chunk_embeddings.append(embedding)
            chunk_ids.append(chunk_id)
            chunk_metadatas.append(chunk_metadata)
            processed_chunks.append(chunk)
            
            # 保存到数据库
            db_chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=idx,
                content=chunk,
                embedding_id=chunk_id,
                metadata=chunk_metadata
            )
            db.add(db_chunk)
        
        # 批量添加到ChromaDB
        if chunk_embeddings:
            collection.add(
                embeddings=chunk_embeddings,
                documents=processed_chunks,
                ids=chunk_ids,
                metadatas=chunk_metadatas
            )
        
        db.commit()
        
        return {
            'message': '文档重新处理成功',
            'document_id': document_id,
            'old_chunk_count': len(existing_chunks),
            'new_chunk_count': len(chunks)
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'重新处理文档失败: {str(e)}'
        )


@router.delete('/{document_id}')
async def delete_document_chunks(
    document_id: int,
    db: Session = Depends(get_db)
):
    """删除文档的所有分块"""
    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).all()
    
    if not chunks:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail='文档不存在'
        )
    
    try:
        client = get_chroma_client()
        collection = client.get_or_create_collection(
            name=settings.CHROMADB_COLLECTION
        )
        
        # 删除向量
        chunk_ids = [chunk.embedding_id for chunk in chunks if chunk.embedding_id]
        if chunk_ids:
            collection.delete(ids=chunk_ids)
        
        # 删除数据库记录
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete()
        db.commit()
        
        return {
            'message': '文档分块已删除',
            'document_id': document_id,
            'deleted_chunks': len(chunks)
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'删除文档分块失败: {str(e)}'
        )