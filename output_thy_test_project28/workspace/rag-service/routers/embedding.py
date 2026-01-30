from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import time

from database import get_db
from models import EmbeddingCache
from schemas import EmbeddingRequest, EmbeddingResponse, BatchEmbeddingRequest, BatchEmbeddingResponse
from utils import get_embedding_model, compute_text_hash, get_text_embedding
from config import settings

router = APIRouter()


@router.post('/single', response_model=EmbeddingResponse)
async def create_embedding(
    request: EmbeddingRequest,
    db: Session = Depends(get_db)
):
    """创建单个文本的嵌入向量"""
    start_time = time.time()
    
    try:
        # 计算文本哈希
        text_hash = compute_text_hash(request.text)
        
        # 检查缓存
        if request.use_cache:
            cached = db.query(EmbeddingCache).filter(
                EmbeddingCache.text_hash == text_hash,
                EmbeddingCache.model_name == settings.EMBEDDING_MODEL_NAME
            ).first()
            
            if cached:
                return EmbeddingResponse(
                    text=request.text,
                    embedding=cached.embedding,
                    dimension=len(cached.embedding),
                    model_name=settings.EMBEDDING_MODEL_NAME
                )
        
        # 生成嵌入
        embedding = get_text_embedding(request.text)
        
        # 保存到缓存
        if request.use_cache:
            cache_entry = EmbeddingCache(
                text_hash=text_hash,
                embedding=embedding,
                model_name=settings.EMBEDDING_MODEL_NAME
            )
            db.add(cache_entry)
            db.commit()
        
        generation_time = time.time() - start_time
        
        return EmbeddingResponse(
            text=request.text,
            embedding=embedding,
            dimension=len(embedding),
            model_name=settings.EMBEDDING_MODEL_NAME
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'生成嵌入失败: {str(e)}'
        )


@router.post('/batch', response_model=BatchEmbeddingResponse)
async def create_batch_embeddings(
    request: BatchEmbeddingRequest,
    db: Session = Depends(get_db)
):
    """批量创建嵌入向量"""
    start_time = time.time()
    
    try:
        model = get_embedding_model()
        embeddings = []
        cache_hits = 0
        
        # 处理每个文本
        texts_to_embed = []
        indices_to_embed = []
        
        for idx, text in enumerate(request.texts):
            text_hash = compute_text_hash(text)
            
            # 检查缓存
            if request.use_cache:
                cached = db.query(EmbeddingCache).filter(
                    EmbeddingCache.text_hash == text_hash,
                    EmbeddingCache.model_name == settings.EMBEDDING_MODEL_NAME
                ).first()
                
                if cached:
                    embeddings.append((idx, cached.embedding))
                    cache_hits += 1
                    continue
            
            texts_to_embed.append(text)
            indices_to_embed.append(idx)
        
        # 批量生成未缓存的嵌入
        if texts_to_embed:
            new_embeddings = model.encode(texts_to_embed, convert_to_numpy=True)
            
            for i, embedding in enumerate(new_embeddings):
                embedding_list = embedding.tolist()
                idx = indices_to_embed[i]
                embeddings.append((idx, embedding_list))
                
                # 保存到缓存
                if request.use_cache:
                    text_hash = compute_text_hash(texts_to_embed[i])
                    cache_entry = EmbeddingCache(
                        text_hash=text_hash,
                        embedding=embedding_list,
                        model_name=settings.EMBEDDING_MODEL_NAME
                    )
                    db.add(cache_entry)
            
            db.commit()
        
        # 按原始顺序排序
        embeddings.sort(key=lambda x: x[0])
        final_embeddings = [emb[1] for emb in embeddings]
        
        generation_time = time.time() - start_time
        
        return BatchEmbeddingResponse(
            embeddings=final_embeddings,
            dimension=len(final_embeddings[0]) if final_embeddings else 0,
            model_name=settings.EMBEDDING_MODEL_NAME,
            count=len(final_embeddings)
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'批量生成嵌入失败: {str(e)}'
        )


@router.get('/model/info')
async def get_model_info():
    """获取嵌入模型信息"""
    return {
        'model_name': settings.EMBEDDING_MODEL_NAME,
        'dimension': settings.EMBEDDING_DIMENSION,
        'max_sequence_length': 512,  # 典型值
        'description': '多语言句子嵌入模型，支持中英文等多种语言'
    }


@router.delete('/cache/clear')
async def clear_embedding_cache(db: Session = Depends(get_db)):
    """清除嵌入缓存"""
    try:
        count = db.query(EmbeddingCache).count()
        db.query(EmbeddingCache).delete()
        db.commit()
        
        return {
            'message': '嵌入缓存已清除',
            'deleted_count': count
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'清除缓存失败: {str(e)}'
        )


@router.get('/cache/stats')
async def get_cache_stats(db: Session = Depends(get_db)):
    """获取缓存统计信息"""
    try:
        total_entries = db.query(EmbeddingCache).count()
        
        # 按模型统计
        from sqlalchemy import func
        model_stats = db.query(
            EmbeddingCache.model_name,
            func.count(EmbeddingCache.id)
        ).group_by(EmbeddingCache.model_name).all()
        
        return {
            'total_entries': total_entries,
            'model_stats': [
                {
                    'model_name': stat[0],
                    'count': stat[1]
                }
                for stat in model_stats
            ]
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f'获取缓存统计失败: {str(e)}'
        )