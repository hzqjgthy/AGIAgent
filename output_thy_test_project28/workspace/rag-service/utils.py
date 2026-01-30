import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
import hashlib
import numpy as np
from typing import List, Dict, Any
from config import settings
import logging

logger = logging.getLogger(__name__)


# 全局变量
_chroma_client = None
_embedding_model = None


def get_chroma_client():
    """获取ChromaDB客户端"""
    global _chroma_client
    if _chroma_client is None:
        try:
            _chroma_client = chromadb.HttpClient(
                host=settings.CHROMADB_URL.replace('http://', '').split(':')[0],
                port=int(settings.CHROMADB_URL.split(':')[2]) if ':' in settings.CHROMADB_URL else 8000
            )
        except Exception as e:
            logger.error(f'ChromaDB连接失败: {e}')
            raise
    return _chroma_client


def get_embedding_model():
    """获取嵌入模型"""
    global _embedding_model
    if _embedding_model is None:
        logger.info(f'加载嵌入模型: {settings.EMBEDDING_MODEL_NAME}')
        _embedding_model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)
        logger.info('嵌入模型加载成功')
    return _embedding_model


def get_text_embedding(text: str) -> List[float]:
    """获取文本的嵌入向量"""
    model = get_embedding_model()
    embedding = model.encode(text, convert_to_numpy=True)
    return embedding.tolist()


def compute_text_hash(text: str) -> str:
    """计算文本哈希"""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def chunk_document(
    content: str,
    chunk_size: int = None,
    chunk_overlap: int = None
) -> List[str]:
    """将文档分块"""
    chunk_size = chunk_size or settings.CHUNK_SIZE
    chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
    
    chunks = []
    start = 0
    content_length = len(content)
    
    while start < content_length:
        end = start + chunk_size
        
        # 如果不是最后一块，尝试在句子边界处分割
        if end < content_length:
            # 寻找最近的句号、问号或感叹号
            for i in range(end, start + chunk_size // 2, -1):
                if content[i] in '。！？.!?\n':
                    end = i + 1
                    break
        
        chunk = content[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        start = end - chunk_overlap
    
    return chunks


def format_search_results(results: List[Any], query: str) -> List[Dict[str, Any]]:
    """格式化搜索结果"""
    formatted_results = []
    
    for i, result in enumerate(results):
        if isinstance(result, dict):
            formatted_result = {
                'id': result.get('id', str(i)),
                'content': result.get('content', ''),
                'metadata': result.get('metadata', {}),
                'score': result.get('score', 0.0)
            }
        else:
            # ChromaDB返回的结果格式
            formatted_result = {
                'id': result.get('id', str(i)),
                'content': result.get('document', ''),
                'metadata': result.get('metadata', {}),
                'score': result.get('distance', 0.0)
            }
        
        formatted_results.append(formatted_result)
    
    # 按分数排序
    formatted_results.sort(key=lambda x: x['score'], reverse=True)
    
    return formatted_results


def calculate_similarity_scores(embeddings: List[List[float]], query_embedding: List[float]) -> List[float]:
    """计算相似度分数"""
    query_vec = np.array(query_embedding)
    scores = []
    
    for emb in embeddings:
        doc_vec = np.array(emb)
        # 使用余弦相似度
        similarity = np.dot(query_vec, doc_vec) / (np.linalg.norm(query_vec) * np.linalg.norm(doc_vec))
        scores.append(float(similarity))
    
    return scores


def merge_metadata(base_metadata: Dict, additional_metadata: Dict) -> Dict:
    """合并元数据"""
    merged = base_metadata.copy()
    merged.update(additional_metadata)
    return merged