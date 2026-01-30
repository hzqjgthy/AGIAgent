"""
向量存储和检索引擎
使用ChromaDB实现向量存储
"""
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional, Tuple
from sentence_transformers import SentenceTransformer
import numpy as np
import logging
from ...core.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """向量存储类"""
    
    def __init__(self):
        """初始化向量存储"""
        self.client = None
        self.embedding_model = None
        self.collection_name = "customer_service_docs"
        self._initialize()
    
    def _initialize(self):
        """初始化ChromaDB客户端和嵌入模型"""
        try:
            # 连接ChromaDB
            self.client = chromadb.HttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # 初始化嵌入模型
            self.embedding_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            
            # 获取或创建集合
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            
            logger.info(f"向量存储初始化成功，集合: {self.collection_name}")
            
        except Exception as e:
            logger.error(f"向量存储初始化失败: {str(e)}")
            raise
    
    def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str]
    ) -> bool:
        """
        添加文档到向量存储
        
        Args:
            documents: 文档内容列表
            metadatas: 元数据列表
            ids: 文档ID列表
            
        Returns:
            是否添加成功
        """
        try:
            # 生成嵌入向量
            embeddings = self.embedding_model.encode(
                documents,
                show_progress_bar=False
            ).tolist()
            
            # 添加到集合
            self.collection.add(
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"成功添加 {len(documents)} 个文档到向量存储")
            return True
            
        except Exception as e:
            logger.error(f"添加文档失败: {str(e)}")
            return False
    
    def similarity_search(
        self,
        query: str,
        n_results: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        相似度搜索
        
        Args:
            query: 查询文本
            n_results: 返回结果数量
            filter_dict: 过滤条件
            
        Returns:
            搜索结果列表
        """
        try:
            # 生成查询向量
            query_embedding = self.embedding_model.encode(
                [query],
                show_progress_bar=False
            ).tolist()
            
            # 执行搜索
            results = self.collection.query(
                query_embeddings=query_embedding,
                n_results=n_results,
                where=filter_dict
            )
            
            # 格式化结果
            formatted_results = []
            if results['documents'] and len(results['documents']) > 0:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        'content': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'id': results['ids'][0][i] if results['ids'] else None,
                        'distance': results['distances'][0][i] if results['distances'] else None,
                        'similarity': 1 - results['distances'][0][i] if results['distances'] else None
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"相似度搜索失败: {str(e)}")
            return []
    
    def similarity_search_with_score(
        self,
        query: str,
        n_results: int = 5,
        score_threshold: float = 0.7
    ) -> List[Tuple[Dict[str, Any], float]]:
        """
        带分数阈值的相似度搜索
        
        Args:
            query: 查询文本
            n_results: 返回结果数量
            score_threshold: 相似度阈值
            
        Returns:
            (结果, 相似度分数) 元组列表
        """
        results = self.similarity_search(query, n_results)
        
        # 过滤低相似度结果
        filtered_results = []
        for result in results:
            similarity = result.get('similarity', 0)
            if similarity >= score_threshold:
                filtered_results.append((result, similarity))
        
        return filtered_results
    
    def delete_documents(self, ids: List[str]) -> bool:
        """
        删除文档
        
        Args:
            ids: 文档ID列表
            
        Returns:
            是否删除成功
        """
        try:
            self.collection.delete(ids=ids)
            logger.info(f"成功删除 {len(ids)} 个文档")
            return True
        except Exception as e:
            logger.error(f"删除文档失败: {str(e)}")
            return False
    
    def update_documents(
        self,
        ids: List[str],
        documents: Optional[List[str]] = None,
        metadatas: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        """
        更新文档
        
        Args:
            ids: 文档ID列表
            documents: 新的文档内容
            metadatas: 新的元数据
            
        Returns:
            是否更新成功
        """
        try:
            if documents:
                embeddings = self.embedding_model.encode(
                    documents,
                    show_progress_bar=False
                ).tolist()
                self.collection.update(
                    ids=ids,
                    embeddings=embeddings,
                    documents=documents
                )
            
            if metadatas:
                self.collection.update(
                    ids=ids,
                    metadatas=metadatas
                )
            
            logger.info(f"成功更新 {len(ids)} 个文档")
            return True
            
        except Exception as e:
            logger.error(f"更新文档失败: {str(e)}")
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        获取集合统计信息
        
        Returns:
            统计信息字典
        """
        try:
            count = self.collection.count()
            return {
                'collection_name': self.collection_name,
                'document_count': count,
                'embedding_model': 'paraphrase-multilingual-MiniLM-L12-v2'
            }
        except Exception as e:
            logger.error(f"获取统计信息失败: {str(e)}")
            return {}
    
    def reset_collection(self) -> bool:
        """
        重置集合（清空所有数据）
        
        Returns:
            是否重置成功
        """
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("成功重置向量存储集合")
            return True
        except Exception as e:
            logger.error(f"重置集合失败: {str(e)}")
            return False


# 创建全局向量存储实例
vector_store = VectorStore()