import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
from app.core.config import settings
from app.services.rag.embedding_service import get_embedding_service
from loguru import logger
import uuid

class VectorStoreService:
    """向量数据库服务（基于ChromaDB）"""
    
    def __init__(self):
        self.client = None
        self.collection = None
        self.embedding_service = get_embedding_service()
        self._initialize_client()
    
    def _initialize_client(self):
        """初始化ChromaDB客户端"""
        try:
            logger.info('Initializing ChromaDB client...')
            self.client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIR,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # 获取或创建默认集合
            self.collection = self.client.get_or_create_collection(
                name='knowledge_base',
                metadata={'hnsw:space': 'cosine'}
            )
            
            logger.info(f'✅ ChromaDB initialized successfully')
            logger.info(f'Collection count: {self.collection.count()}')
        except Exception as e:
            logger.error(f'❌ Failed to initialize ChromaDB: {str(e)}')
            raise
    
    def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        添加文档到向量数据库
        
        Args:
            documents: 文本内容列表
            metadatas: 元数据列表
            ids: 可选的文档ID列表
            
        Returns:
            添加的文档ID列表
        """
        try:
            if not ids:
                ids = [str(uuid.uuid4()) for _ in range(len(documents))]
            
            # 生成嵌入向量
            embeddings = self.embedding_service.get_embeddings(documents)
            
            # 添加到集合
            self.collection.add(
                documents=documents,
                embeddings=embeddings.tolist(),
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f'✅ Added {len(documents)} documents to vector store')
            return ids
        except Exception as e:
            logger.error(f'❌ Failed to add documents: {str(e)}')
            raise
    
    def search(
        self,
        query: str,
        n_results: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        相似性搜索
        
        Args:
            query: 查询文本
            n_results: 返回结果数量
            filter_dict: 元数据过滤条件
            
        Returns:
            搜索结果列表
        """
        try:
            # 生成查询嵌入
            query_embedding = self.embedding_service.get_embeddings(query)
            
            # 执行搜索
            results = self.collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=n_results,
                where=filter_dict
            )
            
            # 格式化结果
            formatted_results = []
            if results['ids'] and results['ids'][0]:
                for i, doc_id in enumerate(results['ids'][0]):
                    formatted_results.append({
                        'id': doc_id,
                        'content': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'distance': results['distances'][0][i] if 'distances' in results else None
                    })
            
            logger.info(f'✅ Found {len(formatted_results)} results for query')
            return formatted_results
        except Exception as e:
            logger.error(f'❌ Failed to search: {str(e)}')
            return []
    
    def delete_documents(self, ids: List[str]) -> bool:
        """
        删除文档
        
        Args:
            ids: 要删除的文档ID列表
            
        Returns:
            是否成功
        """
        try:
            self.collection.delete(ids=ids)
            logger.info(f'✅ Deleted {len(ids)} documents from vector store')
            return True
        except Exception as e:
            logger.error(f'❌ Failed to delete documents: {str(e)}')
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
            ids: 要更新的文档ID列表
            documents: 新的文本内容列表
            metadatas: 新的元数据列表
            
        Returns:
            是否成功
        """
        try:
            update_kwargs = {'ids': ids}
            
            if documents:
                embeddings = self.embedding_service.get_embeddings(documents)
                update_kwargs['embeddings'] = embeddings.tolist()
                update_kwargs['documents'] = documents
            
            if metadatas:
                update_kwargs['metadatas'] = metadatas
            
            self.collection.update(**update_kwargs)
            logger.info(f'✅ Updated {len(ids)} documents in vector store')
            return True
        except Exception as e:
            logger.error(f'❌ Failed to update documents: {str(e)}')
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        try:
            return {
                'total_documents': self.collection.count(),
                'collection_name': self.collection.name
            }
        except Exception as e:
            logger.error(f'❌ Failed to get collection stats: {str(e)}')
            return {}
    
    def clear_collection(self) -> bool:
        """清空集合"""
        try:
            self.client.delete_collection(name='knowledge_base')
            self.collection = self.client.create_collection(
                name='knowledge_base',
                metadata={'hnsw:space': 'cosine'}
            )
            logger.info('✅ Collection cleared successfully')
            return True
        except Exception as e:
            logger.error(f'❌ Failed to clear collection: {str(e)}')
            return False

# 创建全局单例
_vector_store_service = None

def get_vector_store() -> VectorStoreService:
    """获取向量存储服务单例"""
    global _vector_store_service
    if _vector_store_service is None:
        _vector_store_service = VectorStoreService()
    return _vector_store_service