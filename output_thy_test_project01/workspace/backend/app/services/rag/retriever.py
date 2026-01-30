from typing import List, Dict, Any, Optional
from langchain.vectorstores import Chroma
from langchain.embeddings import OpenAIEmbeddings
from langchain.schema import Document
from langchain.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever
from langchain_community.vectorstores import FAISS
from sentence_transformers import SentenceTransformer
import chromadb
from loguru import logger
from app.core.config import settings

class VectorStoreManager:
    """向量存储管理器"""
    
    def __init__(self):
        self.embeddings = None
        self.chroma_client = None
        self.vector_store = None
        self._init_embeddings()
    
    def _init_embeddings(self):
        """初始化嵌入模型"""
        try:
            self.embeddings = OpenAIEmbeddings(
                openai_api_key=settings.OPENAI_API_KEY,
                model=settings.OPENAI_EMBEDDING_MODEL
            )
            logger.info('OpenAI embeddings initialized successfully')
        except Exception as e:
            logger.error(f'Failed to initialize OpenAI embeddings: {e}')
            # 回退到本地模型
            try:
                self.embeddings = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
                logger.info('Using local SentenceTransformer embeddings')
            except Exception as e2:
                logger.error(f'Failed to initialize local embeddings: {e2}')
                raise
    
    def get_chroma_client(self) -> chromadb.Client:
        """获取ChromaDB客户端"""
        if self.chroma_client is None:
            try:
                # 连接到Docker容器中的ChromaDB
                self.chroma_client = chromadb.HttpClient(
                    host=settings.CHROMA_DB_HOST,
                    port=settings.CHROMA_DB_PORT
                )
                logger.info(f'Connected to ChromaDB at {settings.CHROMA_DB_HOST}:{settings.CHROMA_DB_PORT}')
            except Exception as e:
                logger.error(f'Failed to connect to ChromaDB: {e}')
                # 回退到本地持久化存储
                import os
                os.makedirs(settings.VECTOR_DB_DIR, exist_ok=True)
                self.chroma_client = chromadb.PersistentClient(path=settings.VECTOR_DB_DIR)
                logger.info('Using local persistent ChromaDB')
        return self.chroma_client
    
    def get_vector_store(self, collection_name: str) -> Chroma:
        """获取向量存储实例"""
        client = self.get_chroma_client()
        
        try:
            vector_store = Chroma(
                client=client,
                collection_name=collection_name,
                embedding_function=self.embeddings
            )
            logger.info(f'Vector store created/retrieved: {collection_name}')
            return vector_store
        except Exception as e:
            logger.error(f'Failed to get vector store: {e}')
            raise

class RAGRetriever:
    """RAG检索器"""
    
    def __init__(self):
        self.vector_manager = VectorStoreManager()
        self.retrievers = {}
    
    async def add_documents(
        self,
        documents: List[Document],
        collection_name: str,
        metadatas: Optional[List[Dict]] = None
    ) -> bool:
        """添加文档到向量存储"""
        try:
            vector_store = self.vector_manager.get_vector_store(collection_name)
            
            # 添加文档
            if metadatas:
                vector_store.add_documents(documents, metadatas=metadatas)
            else:
                vector_store.add_documents(documents)
            
            logger.info(f'Added {len(documents)} documents to collection: {collection_name}')
            return True
        except Exception as e:
            logger.error(f'Failed to add documents: {e}')
            return False
    
    async def similarity_search(
        self,
        query: str,
        collection_name: str,
        k: int = 5,
        score_threshold: float = 0.7
    ) -> List[Document]:
        """相似度搜索"""
        try:
            vector_store = self.vector_manager.get_vector_store(collection_name)
            
            # 使用相似度搜索并设置分数阈值
            results = vector_store.similarity_search_with_score(
                query,
                k=k
            )
            
            # 过滤低于阈值的结果
            filtered_results = [
                doc for doc, score in results 
                if score >= (1 - score_threshold)  # Chroma使用距离，需要转换
            ]
            
            logger.info(f'Found {len(filtered_results)} documents for query: {query[:50]}...')
            return filtered_results
        except Exception as e:
            logger.error(f'Similarity search failed: {e}')
            return []
    
    async def hybrid_search(
        self,
        query: str,
        documents: List[Document],
        k: int = 5
    ) -> List[Document]:
        """混合检索（向量+关键词）"""
        try:
            # 创建向量检索器
            vector_store = self.vector_manager.get_vector_store('default')
            vector_retriever = vector_store.as_retriever(
                search_kwargs={'k': k * 2}
            )
            
            # 创建BM25检索器
            bm25_retriever = BM25Retriever.from_documents(documents)
            bm25_retriever.k = k * 2
            
            # 创建集成检索器
            ensemble_retriever = EnsembleRetriever(
                retrievers=[vector_retriever, bm25_retriever],
                weights=[0.7, 0.3]
            )
            
            # 执行检索
            results = ensemble_retriever.get_relevant_documents(query)[:k]
            
            logger.info(f'Hybrid search returned {len(results)} documents')
            return results
        except Exception as e:
            logger.error(f'Hybrid search failed: {e}')
            return await self.similarity_search(query, 'default', k=k)
    
    async def mmr_search(
        self,
        query: str,
        collection_name: str,
        k: int = 5,
        diversity: float = 0.5
    ) -> List[Document]:
        """MMR搜索（最大化边际相关性，增加多样性）"""
        try:
            vector_store = self.vector_manager.get_vector_store(collection_name)
            
            results = vector_store.max_marginal_relevance_search(
                query,
                k=k,
                fetch_k=k * 3,
                lambda_mult=diversity
            )
            
            logger.info(f'MMR search returned {len(results)} documents')
            return results
        except Exception as e:
            logger.error(f'MMR search failed: {e}')
            return await self.similarity_search(query, collection_name, k=k)
    
    async def delete_collection(self, collection_name: str) -> bool:
        """删除集合"""
        try:
            client = self.vector_manager.get_chroma_client()
            client.delete_collection(collection_name)
            logger.info(f'Collection deleted: {collection_name}')
            return True
        except Exception as e:
            logger.error(f'Failed to delete collection: {e}')
            return False

# 创建全局实例
rag_retriever = RAGRetriever()