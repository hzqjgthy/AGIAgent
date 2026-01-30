"""
RAG（检索增强生成）服务实现
"""
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings

logger = logging.getLogger(__name__)

class RAGService:
    """RAG服务类"""
    
    def __init__(self):
        """初始化RAG服务"""
        self.collection_name = 'customer_service_kb'
        self.chroma_client = None
        self.collection = None
        self._init_chromadb()
    
    def _init_chromadb(self):
        """初始化ChromaDB向量数据库"""
        try:
            # 创建数据目录
            persist_dir = Path(settings.CHROMA_PERSIST_DIRECTORY)
            persist_dir.mkdir(parents=True, exist_ok=True)
            
            # 初始化ChromaDB客户端
            self.chroma_client = chromadb.PersistentClient(
                path=str(persist_dir),
                settings=ChromaSettings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # 获取或创建集合
            try:
                self.collection = self.chroma_client.get_collection(name=self.collection_name)
                logger.info(f'✅ 已加载现有集合: {self.collection_name}')
            except Exception:
                self.collection = self.chroma_client.create_collection(
                    name=self.collection_name,
                    metadata={'description': '智能客服知识库'}
                )
                logger.info(f'✅ 创建新集合: {self.collection_name}')
                
        except Exception as e:
            logger.error(f'❌ ChromaDB初始化失败: {str(e)}')
            raise
    
    def add_documents(self, documents: List[Dict[str, Any]]) -> List[str]:
        """
        添加文档到向量数据库
        
        Args:
            documents: 文档列表，每个文档包含 content, metadata, id
            
        Returns:
            添加的文档ID列表
        """
        try:
            if not documents:
                return []
            
            # 准备数据
            ids = [doc.get('id', f'doc_{i}') for i, doc in enumerate(documents)]
            texts = [doc['content'] for doc in documents]
            metadatas = [doc.get('metadata', {}) for doc in documents]
            
            # 添加到集合
            self.collection.add(
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f'✅ 成功添加 {len(documents)} 个文档到向量数据库')
            return ids
            
        except Exception as e:
            logger.error(f'❌ 添加文档失败: {str(e)}')
            raise
    
    def similarity_search(
        self, 
        query: str, 
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        相似性搜索
        
        Args:
            query: 查询文本
            n_results: 返回结果数量
            where: 元数据过滤条件
            
        Returns:
            搜索结果列表
        """
        try:
            # 执行搜索
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where
            )
            
            # 格式化结果
            formatted_results = []
            if results and results.get('documents') and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        'content': doc,
                        'metadata': results['metadatas'][0][i] if results.get('metadatas') else {},
                        'distance': results['distances'][0][i] if results.get('distances') else 0,
                        'id': results['ids'][0][i] if results.get('ids') else ''
                    })
            
            logger.info(f'🔍 检索到 {len(formatted_results)} 个相关文档片段')
            return formatted_results
            
        except Exception as e:
            logger.error(f'❌ 相似性搜索失败: {str(e)}')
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
            logger.info(f'✅ 成功删除 {len(ids)} 个文档')
            return True
        except Exception as e:
            logger.error(f'❌ 删除文档失败: {str(e)}')
            return False
    
    def update_document(self, id: str, document: Dict[str, Any]) -> bool:
        """
        更新文档
        
        Args:
            id: 文档ID
            document: 更新的文档内容
            
        Returns:
            是否成功
        """
        try:
            self.collection.update(
                ids=[id],
                documents=[document['content']],
                metadatas=[document.get('metadata', {})]
            )
            logger.info(f'✅ 成功更新文档: {id}')
            return True
        except Exception as e:
            logger.error(f'❌ 更新文档失败: {str(e)}')
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """获取集合统计信息"""
        try:
            count = self.collection.count()
            return {
                'collection_name': self.collection_name,
                'document_count': count,
                'status': 'active'
            }
        except Exception as e:
            logger.error(f'❌ 获取集合统计失败: {str(e)}')
            return {'status': 'error', 'error': str(e)}
    
    def clear_collection(self) -> bool:
        """清空集合"""
        try:
            # 删除并重新创建集合
            self.chroma_client.delete_collection(name=self.collection_name)
            self.collection = self.chroma_client.create_collection(
                name=self.collection_name,
                metadata={'description': '智能客服知识库'}
            )
            logger.info('✅ 集合已清空')
            return True
        except Exception as e:
            logger.error(f'❌ 清空集合失败: {str(e)}')
            return False

# 全局RAG服务实例
rag_service = RAGService()