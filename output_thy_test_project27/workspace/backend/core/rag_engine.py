"""
RAG（检索增强生成）引擎模块
实现向量检索和文档索引功能
"""

from typing import List, Dict, Any, Optional
import logging
import os
import hashlib

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Document:
    """简单的文档类"""
    def __init__(self, page_content: str, metadata: Dict[str, Any] = None):
        self.page_content = page_content
        self.metadata = metadata or {}


class RAGEngine:
    """RAG检索增强生成引擎"""

    def __init__(self, persist_directory: str = "./data/chroma"):
        """
        初始化RAG引擎

        Args:
            persist_directory: 向量数据库持久化目录
        """
        self.persist_directory = persist_directory
        os.makedirs(self.persist_directory, exist_ok=True)

        # 内存存储（简化实现）
        self.documents = []
        self.embeddings = {}

        logger.info("RAG引擎初始化成功")

    def _simple_embed(self, text: str) -> List[float]:
        """简单的文本嵌入（使用hash）"""
        # 创建一个简单的嵌入向量
        import numpy as np
        text_hash = hashlib.md5(text.encode()).hexdigest()
        # 使用hash创建一个384维的向量
        vector = []
        for i in range(384):
            char_val = int(text_hash[i % 32], 16)
            vector.append(char_val / 15.0)
        return vector

    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度"""
        import numpy as np
        try:
            a = np.array(vec1)
            b = np.array(vec2)
            return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8)
        except:
            return 0.0

    def add_documents(self, texts: List[str], metadatas: List[Dict[str, Any]] = None) -> bool:
        """
        添加文档到向量数据库

        Args:
            texts: 文档文本列表
            metadatas: 文档元数据列表

        Returns:
            是否添加成功
        """
        try:
            # 分割文档（简单的按段落分割）
            for i, text in enumerate(texts):
                metadata = metadatas[i] if metadatas and i < len(metadatas) else {}

                # 简单的文本分割
                chunks = self._split_text(text)

                for chunk in chunks:
                    if len(chunk.strip()) > 10:  # 过滤太短的片段
                        doc = Document(
                            page_content=chunk,
                            metadata={**metadata, "chunk_id": len(self.documents)}
                        )
                        self.documents.append(doc)

            logger.info(f"文档添加成功，当前共 {len(self.documents)} 个片段")
            return True

        except Exception as e:
            logger.error(f"添加文档失败: {str(e)}")
            return False

    def _split_text(self, text: str) -> List[str]:
        """简单的文本分割"""
        # 按句子分割
        separators = ["\n\n", "\n", "。", "！", "？", "；", ".", "!", "?", ";"]
        chunks = []
        current_chunk = ""

        for char in text:
            current_chunk += char
            if char in separators:
                if len(current_chunk.strip()) > 0:
                    chunks.append(current_chunk.strip())
                current_chunk = ""

        if len(current_chunk.strip()) > 0:
            chunks.append(current_chunk.strip())

        # 如果没有分割符，按长度分割
        if not chunks and len(text) > 0:
            chunk_size = 500
            for i in range(0, len(text), chunk_size):
                chunks.append(text[i:i+chunk_size])

        return chunks

    def similarity_search(self, query: str, k: int = 5) -> List[Document]:
        """
        相似度搜索

        Args:
            query: 查询文本
            k: 返回结果数量

        Returns:
            相似文档列表
        """
        try:
            if not self.documents:
                return []

            # 简单的关键词匹配
            query_lower = query.lower()
            results = []

            for doc in self.documents:
                content_lower = doc.page_content.lower()
                # 计算匹配分数
                score = 0
                if query_lower in content_lower:
                    score = 1.0
                else:
                    # 计算词汇重叠度
                    query_words = set(query_lower.split())
                    content_words = set(content_lower.split())
                    if query_words & content_words:
                        score = len(query_words & content_words) / len(query_words)

                if score > 0:
                    results.append((doc, score))

            # 按分数排序
            results.sort(key=lambda x: x[1], reverse=True)

            # 返回前k个结果
            return [doc for doc, score in results[:k]]

        except Exception as e:
            logger.error(f"相似度搜索失败: {str(e)}")
            return []

    def similarity_search_with_score(self, query: str, k: int = 5) -> List[tuple]:
        """
        带分数的相似度搜索

        Args:
            query: 查询文本
            k: 返回结果数量

        Returns:
            (文档, 分数)元组列表
        """
        try:
            if not self.documents:
                return []

            # 简单的关键词匹配
            query_lower = query.lower()
            results = []

            for doc in self.documents:
                content_lower = doc.page_content.lower()
                score = 0
                if query_lower in content_lower:
                    score = 1.0
                else:
                    query_words = set(query_lower.split())
                    content_words = set(content_lower.split())
                    if query_words & content_words:
                        score = len(query_words & content_words) / len(query_words)

                if score > 0:
                    results.append((doc, score))

            results.sort(key=lambda x: x[1], reverse=True)
            return results[:k]

        except Exception as e:
            logger.error(f"带分数的相似度搜索失败: {str(e)}")
            return []

    def delete_collection(self):
        """删除当前集合"""
        try:
            self.documents = []
            logger.info("集合删除成功")
        except Exception as e:
            logger.error(f"删除集合失败: {str(e)}")

    def get_collection_count(self) -> int:
        """获取集合中的文档数量"""
        return len(self.documents)