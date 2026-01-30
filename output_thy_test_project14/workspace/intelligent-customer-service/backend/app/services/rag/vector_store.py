"""
向量存储服务 - ChromaDB集成
"""

from typing import List, Dict, Any, Optional
from chromadb.config import Settings as ChromaSettings
from chromadb import Client as ChromaClient
import chromadb
from loguru import logger
import json

from app.core.config import settings


class VectorStoreService:
    """向量存储服务"""
    
    def __init__(self):
        self.client: Optional[ChromaClient] = None
        self.collection = None
        self.collection_name = settings.CHROMA_COLLECTION
    
    async def initialize(self):
        """初始化ChromaDB客户端"""
        try:
            # 创建ChromaDB客户端
            self.client = chromadb.HttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT
            )
            
            # 获取或创建集合
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                logger.info(f'✅ 已连接到现有集合: {self.collection_name}')
            except Exception:
                self.collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={'description': '智能客服知识库'}
                )
                logger.info(f'✅ 创建新集合: {self.collection_name}')
            
            logger.info('✅ ChromaDB向量存储初始化完成')
            
        except Exception as e:
            logger.error(f'❌ ChromaDB初始化失败: {str(e)}')
            raise
    
    async def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: List[str],
        embeddings: Optional[List[List[float]]] = None
    ) -> bool:
        """添加文档到向量库"""
        try:
            if embeddings:
                self.collection.add(
                    documents=documents,
                    metadatas=metadatas,
                    ids=ids,
                    embeddings=embeddings
                )
            else:
                self.collection.add(
                    documents=documents,
                    metadatas=metadatas,
                    ids=ids
                )
            
            logger.info(f'✅ 成功添加 {len(documents)} 个文档到向量库')
            return True
            
        except Exception as e:
            logger.error(f'❌ 添加文档失败: {str(e)}')
            return False
    
    async def search(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        where_document: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """搜索相似文档"""
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where,
                where_document=where_document
            )
            
            logger.info(f'✅ 检索到 {len(results["ids"][0])} 个相关文档')
            return results
            
        except Exception as e:
            logger.error(f'❌ 向量搜索失败: {str(e)}')
            return {'ids': [[]], 'documents': [[]], 'metadatas': [[]], 'distances': [[]]}
    
    async def delete_documents(self, ids: List[str]) -> bool:
        """删除文档"""
        try:
            self.collection.delete(ids=ids)
            logger.info(f'✅ 成功删除 {len(ids)} 个文档')
            return True
            
        except Exception as e:
            logger.error(f'❌ 删除文档失败: {str(e)}')
            return False
    
    async def update_document(
        self,
        doc_id: str,
        document: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        embedding: Optional[List[float]] = None
    ) -> bool:
        """更新文档"""
        try:
            if embedding:
                self.collection.update(
                    ids=[doc_id],
                    documents=[document] if document else None,
                    metadatas=[metadata] if metadata else None,
                    embeddings=[embedding]
                )
            else:
                self.collection.update(
                    ids=[doc_id],
                    documents=[document] if document else None,
                    metadatas=[metadata] if metadata else None
                )
            
            logger.info(f'✅ 成功更新文档: {doc_id}')
            return True
            
        except Exception as e:
            logger.error(f'❌ 更新文档失败: {str(e)}')
            return False
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        try:
            count = self.collection.count()
            return {
                'collection_name': self.collection_name,
                'document_count': count,
                'status': 'active'
            }
        except Exception as e:
            logger.error(f'❌ 获取统计信息失败: {str(e)}')
            return {'status': 'error', 'error': str(e)}
    
    async def clear_collection(self) -> bool:
        """清空集合（危险操作）"""
        try:
            self.client.delete_collection(name=self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={'description': '智能客服知识库'}
            )
            logger.info('✅ 集合已清空')
            return True
        except Exception as e:
            logger.error(f'❌ 清空集合失败: {str(e)}')
            return False


# 单例实例
vector_store_service = VectorStoreService()