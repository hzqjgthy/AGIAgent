from sentence_transformers import SentenceTransformer
from typing import List, Union
import numpy as np
from app.core.config import settings
from loguru import logger
import pickle
import os

class EmbeddingService:
    """文本嵌入服务"""
    
    def __init__(self):
        self.model = None
        self.model_name = settings.EMBEDDING_MODEL
        self._load_model()
    
    def _load_model(self):
        """加载嵌入模型"""
        try:
            logger.info(f'Loading embedding model: {self.model_name}')
            self.model = SentenceTransformer(self.model_name)
            logger.info(f'✅ Embedding model loaded successfully')
            logger.info(f'Model dimension: {self.model.get_sentence_embedding_dimension()}')
        except Exception as e:
            logger.error(f'❌ Failed to load embedding model: {str(e)}')
            raise
    
    def get_embeddings(self, texts: Union[str, List[str]], batch_size: int = 32) -> np.ndarray:
        """
        获取文本的嵌入向量
        
        Args:
            texts: 单个文本或文本列表
            batch_size: 批处理大小
            
        Returns:
            嵌入向量数组
        """
        try:
            if isinstance(texts, str):
                texts = [texts]
            
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=len(texts) > 100,
                convert_to_numpy=True
            )
            
            return embeddings
        except Exception as e:
            logger.error(f'❌ Failed to get embeddings: {str(e)}')
            raise
    
    def get_embedding_dimension(self) -> int:
        """获取嵌入向量的维度"""
        return self.model.get_sentence_embedding_dimension()
    
    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        计算两个嵌入向量的余弦相似度
        
        Args:
            embedding1: 第一个嵌入向量
            embedding2: 第二个嵌入向量
            
        Returns:
            相似度分数（0-1之间）
        """
        try:
            # 确保向量是2D的
            if len(embedding1.shape) == 1:
                embedding1 = embedding1.reshape(1, -1)
            if len(embedding2.shape) == 1:
                embedding2 = embedding2.reshape(1, -1)
            
            # 计算余弦相似度
            from sklearn.metrics.pairwise import cosine_similarity
            similarity = cosine_similarity(embedding1, embedding2)[0][0]
            
            return float(similarity)
        except Exception as e:
            logger.error(f'❌ Failed to compute similarity: {str(e)}')
            return 0.0
    
    def batch_encode(self, texts: List[str], batch_size: int = 32) -> List[np.ndarray]:
        """
        批量编码文本
        
        Args:
            texts: 文本列表
            batch_size: 批处理大小
            
        Returns:
            嵌入向量列表
        """
        try:
            embeddings = self.get_embeddings(texts, batch_size)
            return [emb for emb in embeddings]
        except Exception as e:
            logger.error(f'❌ Failed to batch encode: {str(e)}')
            raise

# 创建全局单例
_embedding_service = None

def get_embedding_service() -> EmbeddingService:
    """获取嵌入服务单例"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service