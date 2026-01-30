"""
向量检索服务 (Vector RAG)
使用Qdrant向量数据库进行语义检索
"""
from typing import List, Dict, Any, Optional
from loguru import logger
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue

from app.core.config import settings


class VectorRAGService:
    """向量检索服务"""
    
    def __init__(self):
        """初始化Qdrant客户端"""
        self.client = None
        self.collection_name = "knowledge_base"
        self.vector_size = 1536  # OpenAI text-embedding-ada-002 的维度
        self._initialize_client()
    
    def _initialize_client(self):
        """初始化Qdrant客户端"""
        try:
            self.client = QdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT,
            )
            self._create_collection()
            logger.success("向量数据库连接成功")
        except Exception as e:
            logger.warning(f"向量数据库连接失败: {e}")
    
    def _create_collection(self):
        """创建集合（如果不存在）"""
        try:
            collections = self.client.get_collections().collections
            collection_names = [c.name for c in collections]
            
            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=self.vector_size,
                        distance=Distance.COSINE
                    )
                )
                logger.success(f"创建向量集合: {self.collection_name}")
        except Exception as e:
            logger.error(f"创建集合失败: {e}")
    
    async def search(
        self,
        query: str,
        top_k: int = 5,
        score_threshold: float = 0.5,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        向量检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            score_threshold: 相似度阈值
            filter_dict: 过滤条件
        
        Returns:
            检索结果列表
        """
        try:
            if not self.client:
                logger.warning("向量数据库未连接")
                return []
            
            # 生成查询向量（这里使用简化版，实际应调用OpenAI Embedding API）
            query_vector = await self._get_embedding(query)
            
            # 构建过滤条件
            query_filter = None
            if filter_dict:
                conditions = []
                for key, value in filter_dict.items():
                    conditions.append(
                        FieldCondition(
                            key=key,
                            match=MatchValue(value=value)
                        )
                    )
                if conditions:
                    query_filter = Filter(must=conditions)
            
            # 执行检索
            results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                query_filter=query_filter,
                limit=top_k,
                score_threshold=score_threshold
            )
            
            # 格式化结果
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "content": result.payload.get("content", ""),
                    "metadata": result.payload.get("metadata", {}),
                    "score": result.score
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"向量检索失败: {e}")
            return []
    
    async def _get_embedding(self, text: str) -> List[float]:
        """
        获取文本向量
        
        Args:
            text: 输入文本
        
        Returns:
            向量数组
        """
        # 实际实现中应调用OpenAI的Embedding API
        # 这里提供一个简单的模拟实现
        import hashlib
        
        # 使用哈希函数生成伪向量（仅用于演示）
        hash_obj = hashlib.sha256(text.encode())
        hash_hex = hash_obj.hexdigest()
        
        # 将哈希值转换为向量
        vector = []
        for i in range(0, min(len(hash_hex), 384), 2):
            byte_val = int(hash_hex[i:i+2], 16)
            normalized = (byte_val - 128) / 128.0
            vector.append(normalized)
        
        # 填充到指定维度
        while len(vector) < self.vector_size:
            vector.extend(vector[:min(self.vector_size - len(vector), len(vector))])
        
        return vector[:self.vector_size]
    
    def index_documents(self, documents: List[Dict[str, Any]]) -> bool:
        """
        批量索引文档到向量数据库
        
        Args:
            documents: 文档列表，每个文档包含 content 和 metadata
        
        Returns:
            是否成功
        """
        try:
            if not self.client:
                logger.warning("向量数据库未连接")
                return False
            
            points = []
            for idx, doc in enumerate(documents):
                # 这里应该调用真实的embedding API
                # 为演示，使用随机向量
                import random
                vector = [random.uniform(-1, 1) for _ in range(self.vector_size)]
                
                point = PointStruct(
                    id=idx,  # 实际应该使用唯一ID
                    vector=vector,
                    payload={
                        "content": doc["content"],
                        "metadata": doc["metadata"]
                    }
                )
                points.append(point)
            
            # 批量插入
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            
            logger.success(f"成功索引 {len(documents)} 个文档块")
            return True
            
        except Exception as e:
            logger.error(f"索引文档失败: {e}")
            return False
    
    def delete_document(self, doc_id: int) -> bool:
        """
        从向量数据库删除指定文档的所有块
        
        Args:
            doc_id: 文档ID
        
        Returns:
            是否成功
        """
        try:
            if not self.client:
                return False
            
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="metadata.doc_id",
                            match=MatchValue(value=doc_id)
                        )
                    ]
                )
            )
            
            logger.success(f"删除文档 {doc_id} 的向量索引")
            return True
            
        except Exception as e:
            logger.error(f"删除文档索引失败: {e}")
            return False


# 全局单例
vector_rag_service = VectorRAGService()