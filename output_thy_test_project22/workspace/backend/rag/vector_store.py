"""
向量存储管理
使用ChromaDB作为向量数据库
"""

import chromadb
from chromadb.config import Settings as ChromaSettings
from typing import List, Dict, Any, Optional
import logging
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """向量存储管理器"""
    
    def __init__(self):
        """初始化向量存储"""
        # 创建数据目录
        Path(settings.VECTOR_DB_PATH).mkdir(parents=True, exist_ok=True)
        
        # 初始化ChromaDB客户端
        self.client = chromadb.PersistentClient(
            path=settings.VECTOR_DB_PATH,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # 获取或创建集合
        self.collection = self.client.get_or_create_collection(
            name=settings.VECTOR_DB_COLLECTION,
            metadata={"hnsw:space": "cosine"}
        )
        
        logger.info(f"向量存储初始化完成: {settings.VECTOR_DB_PATH}")
    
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
            是否成功
        """
        try:
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"成功添加 {len(documents)} 个文档到向量存储")
            return True
        except Exception as e:
            logger.error(f"添加文档到向量存储失败: {str(e)}")
            return False
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索相似文档
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            filter: 过滤条件
            
        Returns:
            搜索结果列表
        """
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k,
                where=filter
            )
            
            # 格式化结果
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        'content': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'score': 1.0 - (results['distances'][0][i] if results['distances'] else 0),
                        'id': results['ids'][0][i] if results['ids'] else ''
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"搜索向量存储失败: {str(e)}")
            return []
    
    def delete_documents(self, ids: List[str]) -> bool:
        """
        删除文档
        
        Args:
            ids: 文档ID列表
            
        Returns:
            是否成功
        """
        try:
            self.collection.delete(ids=ids)
            logger.info(f"成功删除 {len(ids)} 个文档")
            return True
        except Exception as e:
            logger.error(f"删除文档失败: {str(e)}")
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
                'total_documents': count,
                'collection_name': settings.VECTOR_DB_COLLECTION
            }
        except Exception as e:
            logger.error(f"获取集合统计失败: {str(e)}")
            return {'total_documents': 0, 'collection_name': settings.VECTOR_DB_COLLECTION}
    
    def reset_collection(self) -> bool:
        """
        重置集合（清空所有数据）
        
        Returns:
            是否成功
        """
        try:
            self.client.delete_collection(settings.VECTOR_DB_COLLECTION)
            self.collection = self.client.get_or_create_collection(
                name=settings.VECTOR_DB_COLLECTION,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("集合重置成功")
            return True
        except Exception as e:
            logger.error(f"集合重置失败: {str(e)}")
            return False


# 全局单例
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """获取向量存储单例"""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store