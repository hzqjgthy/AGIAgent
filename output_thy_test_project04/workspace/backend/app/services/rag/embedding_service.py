"""
向量嵌入服务
支持多种embedding模型
"""
from typing import List, Optional
import numpy as np
from sentence_transformers import SentenceTransformer
from ..core.config import settings
import logging

logger = logging.getLogger(__name__)


class EmbeddingService:
    """嵌入服务类"""
    
    def __init__(self, model_name: str = None):
        """
        初始化嵌入服务
        Args:
            model_name: 模型名称，默认使用配置中的模型
        """
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """加载嵌入模型"""
        try:
            # 使用sentence-transformers作为本地模型
            if 'text-embedding' in self.model_name:
                # 如果是OpenAI的模型，使用sentence-transformers的对应模型
                self.model = SentenceTransformer('all-MiniLM-L6-v2')
                logger.info(f'使用本地模型: all-MiniLM-L6-v2')
            else:
                self.model = SentenceTransformer(self.model_name)
                logger.info(f'加载模型: {self.model_name}')
        except Exception as e:
            logger.error(f'加载模型失败: {e}')
            # 降级使用默认模型
            self.model = SentenceTransformer('all-MiniLM-L6-v2')
    
    def embed_text(self, text: str) -> List[float]:
        """
        对单个文本进行嵌入
        Args:
            text: 输入文本
        Returns:
            嵌入向量
        """
        try:
            embedding = self.model.encode(text, convert_to_numpy=True)
            return embedding.tolist()
        except Exception as e:
            logger.error(f'文本嵌入失败: {e}')
            return [0.0] * 384  # 返回零向量
    
    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        批量文本嵌入
        Args:
            texts: 输入文本列表
        Returns:
            嵌入向量列表
        """
        try:
            embeddings = self.model.encode(texts, convert_to_numpy=True)
            return embeddings.tolist()
        except Exception as e:
            logger.error(f'批量嵌入失败: {e}')
            return [[0.0] * 384] * len(texts)
    
    def compute_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        计算两个嵌入向量的余弦相似度
        Args:
            embedding1: 向量1
            embedding2: 向量2
        Returns:
            相似度分数(0-1)
        """
        try:
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # 余弦相似度
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
        except Exception as e:
            logger.error(f'计算相似度失败: {e}')
            return 0.0


# 全局单例
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """获取嵌入服务单例"""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service