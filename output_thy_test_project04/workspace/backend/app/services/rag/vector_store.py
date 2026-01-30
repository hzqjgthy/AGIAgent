"""
向量存储和检索服务
使用ChromaDB作为向量数据库
"""
from typing import List, Dict, Optional, Tuple
import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
import logging
from ..core.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """向量存储服务类"""
    
    def __init__(self, persist_directory: str = None):
        """
        初始化向量存储
        Args:
            persist_directory: 持久化目录
        """
        self.persist_directory = persist_directory or settings.CHROMA_PERSIST_DIRECTORY
        
        # 初始化ChromaDB客户端
        self.client = chromadb.PersistentClient(
            path=self.persist_directory,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # 集合名称
        self.collection_name = 'knowledge_base'
        self.collection = None
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        
        self._initialize_collection()
    
    def _initialize_collection(self):
        """初始化或获取集合"""
        try:
            # 尝试获取现有集合
            self.collection = self.client.get_collection(name=self.collection_name)
            logger.info(f'加载现有集合: {self.collection_name}')
        except Exception:
            # 创建新集合
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={'description': '知识库向量存储'}
            )
            logger.info(f'创建新集合: {self.collection_name}')
    
    def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict],
        ids: List[str]
    ) -> bool:
        """
        添加文档到向量存储
        Args:
            documents: 文档文本列表
            metadatas: 元数据列表
            ids: 文档ID列表
        Returns:
            是否成功
        """
        try:
            # 生成embeddings
            embeddings = self.embedding_model.encode(
                documents,
                convert_to_numpy=True
            ).tolist()
            
            # 添加到集合
            self.collection.add(
                documents=documents,
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f'成功添加 {len(documents)} 个文档')
            return True
            
        except Exception as e:
            logger.error(f'添加文档失败: {e}')
            return False
    
    def search(
        self,
        query: str,
        n_results: int = 5,
        filter_metadata: Optional[Dict] = None
    ) -> List[Dict]:
        """
        向量检索
        Args:
            query: 查询文本
            n_results: 返回结果数量
            filter_metadata: 元数据过滤条件
        Returns:
            检索结果列表
        """
        try:
            # 生成查询向量
            query_embedding = self.embedding_model.encode(
                [query],
                convert_to_numpy=True
            ).tolist()
            
            # 搜索
            results = self.collection.query(
                query_embeddings=query_embedding,
                n_results=n_results,
                where=filter_metadata
            )
            
            # 格式化结果
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        'content': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'] else {},
                        'distance': results['distances'][0][i] if results['distances'] else 0,
                        'id': results['ids'][0][i] if results['ids'] else ''
                    })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f'向量检索失败: {e}')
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
            logger.info(f'成功删除 {len(ids)} 个文档')
            return True
        except Exception as e:
            logger.error(f'删除文档失败: {e}')
            return False
    
    def update_document(
        self,
        doc_id: str,
        document: str,
        metadata: Dict
    ) -> bool:
        """
        更新文档
        Args:
            doc_id: 文档ID
            document: 新文档内容
            metadata: 新元数据
        Returns:
            是否成功
        """
        try:
            # 生成新的embedding
            embedding = self.embedding_model.encode(
                [document],
                convert_to_numpy=True
            ).tolist()
            
            # 更新
            self.collection.update(
                ids=[doc_id],
                documents=[document],
                embeddings=embedding,
                metadatas=[metadata]
            )
            
            logger.info(f'成功更新文档: {doc_id}')
            return True
            
        except Exception as e:
            logger.error(f'更新文档失败: {e}')
            return False
    
    def get_collection_stats(self) -> Dict:
        """
        获取集合统计信息
        Returns:
            统计信息字典
        """
        try:
            count = self.collection.count()
            return {
                'total_documents': count,
                'collection_name': self.collection_name
            }
        except Exception as e:
            logger.error(f'获取统计信息失败: {e}')
            return {'total_documents': 0, 'collection_name': self.collection_name}
    
    def reset_collection(self) -> bool:
        """
        重置集合（删除所有数据）
        Returns:
            是否成功
        """
        try:
            self.client.delete_collection(name=self.collection_name)
            self._initialize_collection()
            logger.info('成功重置集合')
            return True
        except Exception as e:
            logger.error(f'重置集合失败: {e}')
            return False


# 全局单例
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """获取向量存储单例"""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store