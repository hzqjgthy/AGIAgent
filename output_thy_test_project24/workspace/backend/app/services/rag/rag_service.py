"""
RAG (Retrieval-Augmented Generation) 服务
实现文档向量化、检索和增强生成
"""

from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
from chromadb import Client, Collection
from chromadb.config import Settings as ChromaSettings
from app.core.config import settings
import numpy as np
from loguru import logger


class RAGService:
    """RAG服务类"""
    
    def __init__(self):
        """初始化RAG服务"""
        # 初始化嵌入模型
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.embedding_dimension = 384  # all-MiniLM-L6-v2的维度
        
        # 初始化向量数据库
        self.chroma_client = Client(Settings(
            anonymized_telemetry=False,
            allow_reset=True
        ))
        
        # 获取或创建集合
        self.collection = self._get_or_create_collection()
        
        logger.info('RAG服务初始化完成')
    
    def _get_or_create_collection(self) -> Collection:
        """获取或创建向量集合"""
        try:
            collection = self.chroma_client.get_collection('knowledge_base')
            logger.info('使用已存在的向量集合')
        except:
            collection = self.chroma_client.create_collection(
                name='knowledge_base',
                metadata={'hnsw:space': 'cosine'}
            )
            logger.info('创建新的向量集合')
        return collection
    
    def embed_text(self, text: str) -> List[float]:
        """
        将文本转换为向量嵌入
        
        Args:
            text: 待嵌入的文本
            
        Returns:
            向量嵌入列表
        """
        try:
            embedding = self.embedding_model.encode(text)
            return embedding.tolist()
        except Exception as e:
            logger.error(f'文本嵌入失败: {str(e)}')
            raise
    
    def add_documents(
        self,
        documents: List[Dict[str, Any]],
        knowledge_base_id: int
    ) -> List[str]:
        """
        添加文档到向量数据库
        
        Args:
            documents: 文档列表，每个文档包含id、content、metadata
            knowledge_base_id: 知识库ID
            
        Returns:
            添加的文档ID列表
        """
        try:
            ids = []
            texts = []
            embeddings = []
            metadatas = []
            
            for doc in documents:
                doc_id = f'{knowledge_base_id}_{doc["id"]}'
                content = doc.get('content', '')
                metadata = doc.get('metadata', {})
                metadata['knowledge_base_id'] = knowledge_base_id
                
                # 生成嵌入
                embedding = self.embed_text(content)
                
                ids.append(doc_id)
                texts.append(content)
                embeddings.append(embedding)
                metadatas.append(metadata)
            
            # 批量添加到向量数据库
            self.collection.add(
                ids=ids,
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas
            )
            
            logger.info(f'成功添加 {len(documents)} 个文档到向量数据库')
            return ids
            
        except Exception as e:
            logger.error(f'添加文档失败: {str(e)}')
            raise
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        knowledge_base_id: Optional[int] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        向量检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            knowledge_base_id: 知识库ID过滤
            filters: 额外的过滤条件
            
        Returns:
            检索结果列表
        """
        try:
            # 生成查询向量
            query_embedding = self.embed_text(query)
            
            # 构建过滤条件
            where = {}
            if knowledge_base_id:
                where['knowledge_base_id'] = knowledge_base_id
            if filters:
                where.update(filters)
            
            # 执行检索
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where if where else None
            )
            
            # 格式化结果
            documents = []
            if results['ids'] and results['ids'][0]:
                for i, doc_id in enumerate(results['ids'][0]):
                    documents.append({
                        'id': doc_id,
                        'content': results['documents'][0][i],
                        'metadata': results['metadatas'][0][i],
                        'score': results['distances'][0][i]
                    })
            
            logger.info(f'检索到 {len(documents)} 个相关文档')
            return documents
            
        except Exception as e:
            logger.error(f'向量检索失败: {str(e)}')
            raise
    
    def delete_documents(self, document_ids: List[str]) -> int:
        """
        从向量数据库删除文档
        
        Args:
            document_ids: 文档ID列表
            
        Returns:
            删除的文档数量
        """
        try:
            self.collection.delete(ids=document_ids)
            logger.info(f'成功删除 {len(document_ids)} 个文档')
            return len(document_ids)
        except Exception as e:
            logger.error(f'删除文档失败: {str(e)}')
            raise
    
    def update_document(
        self,
        document_id: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        更新向量数据库中的文档
        
        Args:
            document_id: 文档ID
            content: 新内容
            metadata: 新元数据
            
        Returns:
            是否更新成功
        """
        try:
            # 删除旧文档
            self.delete_documents([document_id])
            
            # 添加新文档
            embedding = self.embed_text(content)
            
            self.collection.add(
                ids=[document_id],
                documents=[content],
                embeddings=[embedding],
                metadatas=[metadata or {}]
            )
            
            logger.info(f'成功更新文档 {document_id}')
            return True
            
        except Exception as e:
            logger.error(f'更新文档失败: {str(e)}')
            raise
    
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
                'embedding_dimension': self.embedding_dimension
            }
        except Exception as e:
            logger.error(f'获取统计信息失败: {str(e)}')
            return {'total_documents': 0, 'embedding_dimension': self.embedding_dimension}
    
    def clear_collection(self) -> bool:
        """
        清空集合
        
        Returns:
            是否清空成功
        """
        try:
            self.chroma_client.delete_collection('knowledge_base')
            self.collection = self._get_or_create_collection()
            logger.info('成功清空向量集合')
            return True
        except Exception as e:
            logger.error(f'清空集合失败: {str(e)}')
            raise


# 全局RAG服务实例
rag_service = RAGService()