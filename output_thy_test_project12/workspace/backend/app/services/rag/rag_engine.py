from typing import List, Dict, Any, Optional
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma, FAISS
from langchain.docstore.document import Document
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever
import chromadb
from loguru import logger
import os
from ...core.config import settings

class RAGEngine:
    '''
    RAG检索增强生成引擎
    支持多种检索策略：向量检索、BM25、混合检索
    '''
    
    def __init__(self, 
                 vector_store_type: str = 'chroma',
                 embedding_model: str = None):
        self.vector_store_type = vector_store_type
        self.embedding_model = embedding_model or settings.OPENAI_EMBEDDING_MODEL
        self.embeddings = OpenAIEmbeddings(
            model=self.embedding_model,
            openai_api_key=settings.OPENAI_API_KEY
        )
        
        # 文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=['\n\n', '\n', '。', '！', '？', '；', ' ', '']
        )
        
        # 初始化向量存储
        self.vector_store = None
        self.bm25_retriever = None
        self.ensemble_retriever = None
        
        logger.info(f'RAG引擎初始化完成，向量存储类型: {vector_store_type}')
    
    def create_vector_store(self, 
                           documents: List[Document],
                           persist_directory: str = None,
                           collection_name: str = 'default') -> Any:
        '''
        创建向量存储
        
        Args:
            documents: 文档列表
            persist_directory: 持久化目录
            collection_name: 集合名称
            
        Returns:
            向量存储实例
        '''
        try:
            if self.vector_store_type == 'chroma':
                persist_dir = persist_directory or settings.CHROMA_PERSIST_DIRECTORY
                os.makedirs(persist_dir, exist_ok=True)
                
                self.vector_store = Chroma.from_documents(
                    documents=documents,
                    embedding=self.embeddings,
                    collection_name=collection_name,
                    persist_directory=persist_dir
                )
                
                logger.info(f'Chroma向量存储创建成功，文档数: {len(documents)}')
                
            elif self.vector_store_type == 'faiss':
                self.vector_store = FAISS.from_documents(
                    documents=documents,
                    embedding=self.embeddings
                )
                
                # 保存FAISS索引
                index_path = persist_directory or settings.FAISS_INDEX_PATH
                os.makedirs(os.path.dirname(index_path) or '.', exist_ok=True)
                self.vector_store.save_local(index_path)
                
                logger.info(f'FAISS向量存储创建成功，文档数: {len(documents)}')
            
            return self.vector_store
            
        except Exception as e:
            logger.error(f'创建向量存储失败: {str(e)}')
            raise
    
    def load_vector_store(self,
                          persist_directory: str,
                          collection_name: str = 'default',
                          vector_store_type: str = None) -> Any:
        '''
        加载已存在的向量存储
        
        Args:
            persist_directory: 持久化目录
            collection_name: 集合名称
            vector_store_type: 向量存储类型
            
        Returns:
            向量存储实例
        '''
        try:
            store_type = vector_store_type or self.vector_store_type
            
            if store_type == 'chroma':
                self.vector_store = Chroma(
                    collection_name=collection_name,
                    embedding_function=self.embeddings,
                    persist_directory=persist_directory
                )
                
            elif store_type == 'faiss':
                self.vector_store = FAISS.load_local(
                    persist_directory,
                    self.embeddings,
                    allow_dangerous_deserialization=True
                )
            
            logger.info(f'向量存储加载成功: {persist_directory}')
            return self.vector_store
            
        except Exception as e:
            logger.error(f'加载向量存储失败: {str(e)}')
            raise
    
    def add_documents(self, documents: List[Document]) -> List[str]:
        '''
        添加文档到向量存储
        
        Args:
            documents: 文档列表
            
        Returns:
            文档ID列表
        '''
        try:
            if not self.vector_store:
                raise ValueError('向量存储未初始化')
            
            ids = self.vector_store.add_documents(documents)
            logger.info(f'成功添加 {len(documents)} 个文档到向量存储')
            return ids
            
        except Exception as e:
            logger.error(f'添加文档失败: {str(e)}')
            raise
    
    def similarity_search(self,
                         query: str,
                         k: int = None,
                         filter_dict: Dict[str, Any] = None) -> List[Document]:
        '''
        相似度搜索
        
        Args:
            query: 查询文本
            k: 返回结果数量
            filter_dict: 过滤条件
            
        Returns:
            相关文档列表
        '''
        try:
            k = k or settings.TOP_K_RESULTS
            
            if self.vector_store_type == 'chroma':
                results = self.vector_store.similarity_search(
                    query=query,
                    k=k,
                    filter=filter_dict
                )
            else:  # faiss
                results = self.vector_store.similarity_search(query, k=k)
            
            logger.info(f'相似度搜索完成，查询: {query}, 结果数: {len(results)}')
            return results
            
        except Exception as e:
            logger.error(f'相似度搜索失败: {str(e)}')
            return []
    
    def similarity_search_with_score(self,
                                    query: str,
                                    k: int = None) -> List[tuple[Document, float]]:
        '''
        带分数的相似度搜索
        
        Args:
            query: 查询文本
            k: 返回结果数量
            
        Returns:
            (文档, 分数)元组列表
        '''
        try:
            k = k or settings.TOP_K_RESULTS
            
            if self.vector_store_type == 'chroma':
                results = self.vector_store.similarity_search_with_score(query, k=k)
            else:  # faiss
                results = self.vector_store.similarity_search_with_score(query, k=k)
            
            logger.info(f'带分数相似度搜索完成，查询: {query}')
            return results
            
        except Exception as e:
            logger.error(f'带分数相似度搜索失败: {str(e)}')
            return []
    
    def mmr_search(self,
                  query: str,
                  k: int = None,
                  fetch_k: int = None,
                  lambda_mult: float = 0.5) -> List[Document]:
        '''
        MMR（Maximal Marginal Relevance）搜索
        平衡相关性和多样性
        
        Args:
            query: 查询文本
            k: 返回结果数量
            fetch_k: 初始检索数量
            lambda_mult: 多样性权重（0-1），越小多样性越高
            
        Returns:
            文档列表
        '''
        try:
            k = k or settings.TOP_K_RESULTS
            fetch_k = fetch_k or k * 2
            
            if self.vector_store_type == 'chroma':
                results = self.vector_store.max_marginal_relevance_search(
                    query=query,
                    k=k,
                    fetch_k=fetch_k,
                    lambda_mult=lambda_mult
                )
            else:  # faiss
                results = self.vector_store.max_marginal_relevance_search(
                    query, 
                    k=k, 
                    fetch_k=fetch_k, 
                    lambda_mult=lambda_mult
                )
            
            logger.info(f'MMR搜索完成，查询: {query}, 结果数: {len(results)}')
            return results
            
        except Exception as e:
            logger.error(f'MMR搜索失败: {str(e)}')
            return []
    
    def create_bm25_retriever(self, documents: List[Document], k: int = None) -> BM25Retriever:
        '''
        创建BM25检索器（稀疏检索）
        
        Args:
            documents: 文档列表
            k: 返回结果数量
            
        Returns:
            BM25检索器
        '''
        try:
            k = k or settings.TOP_K_RESULTS
            self.bm25_retriever = BM25Retriever.from_documents(
                documents, 
                search_kwargs={'k': k}
            )
            logger.info(f'BM25检索器创建成功，文档数: {len(documents)}')
            return self.bm25_retriever
            
        except Exception as e:
            logger.error(f'创建BM25检索器失败: {str(e)}')
            raise
    
    def create_ensemble_retriever(self,
                                 documents: List[Document],
                                 weights: List[float] = None,
                                 k: int = None) -> EnsembleRetriever:
        '''
        创建集成检索器（混合检索：稠密+稀疏）
        
        Args:
            documents: 文档列表
            weights: 检索器权重 [向量权重, BM25权重]
            k: 返回结果数量
            
        Returns:
            集成检索器
        '''
        try:
            k = k or settings.TOP_K_RESULTS
            weights = weights or [0.5, 0.5]
            
            # 创建向量检索器
            vector_retriever = self.vector_store.as_retriever(
                search_kwargs={'k': k}
            )
            
            # 创建BM25检索器
            if not self.bm25_retriever:
                self.create_bm25_retriever(documents, k)
            
            # 创建集成检索器
            self.ensemble_retriever = EnsembleRetriever(
                retrievers=[vector_retriever, self.bm25_retriever],
                weights=weights
            )
            
            logger.info(f'集成检索器创建成功，权重: {weights}')
            return self.ensemble_retriever
            
        except Exception as e:
            logger.error(f'创建集成检索器失败: {str(e)}')
            raise
    
    def hybrid_search(self,
                     query: str,
                     k: int = None,
                     weights: List[float] = None) -> List[Document]:
        '''
        混合检索（向量+BM25）
        
        Args:
            query: 查询文本
            k: 返回结果数量
            weights: 检索器权重
            
        Returns:
            文档列表
        '''
        try:
            k = k or settings.TOP_K_RESULTS
            
            if self.ensemble_retriever:
                results = self.ensemble_retriever.get_relevant_documents(query)
            else:
                # 如果没有集成检索器，使用向量检索
                results = self.similarity_search(query, k)
            
            logger.info(f'混合检索完成，查询: {query}, 结果数: {len(results)}')
            return results[:k]
            
        except Exception as e:
            logger.error(f'混合检索失败: {str(e)}')
            return []
    
    def delete_documents(self, document_ids: List[str]) -> bool:
        '''
        从向量存储中删除文档
        
        Args:
            document_ids: 文档ID列表
            
        Returns:
            是否成功
        '''
        try:
            if self.vector_store_type == 'chroma':
                self.vector_store.delete(ids=document_ids)
            else:
                # FAISS不支持删除，需要重建索引
                logger.warning('FAISS不支持直接删除文档')
                return False
            
            logger.info(f'成功删除 {len(document_ids)} 个文档')
            return True
            
        except Exception as e:
            logger.error(f'删除文档失败: {str(e)}')
            return False
    
    def split_text(self, text: str) -> List[str]:
        '''
        分割文本为块
        
        Args:
            text: 输入文本
            
        Returns:
            文本块列表
        '''
        try:
            chunks = self.text_splitter.split_text(text)
            logger.info(f'文本分割完成，原文本长度: {len(text)}, 块数: {len(chunks)}')
            return chunks
            
        except Exception as e:
            logger.error(f'文本分割失败: {str(e)}')
            return []
    
    def clear_vector_store(self) -> bool:
        '''
        清空向量存储
        
        Returns:
            是否成功
        '''
        try:
            if self.vector_store_type == 'chroma':
                self.vector_store.delete_collection()
            else:
                logger.warning('FAISS索引需要手动删除文件')
                return False
            
            logger.info('向量存储已清空')
            return True
            
        except Exception as e:
            logger.error(f'清空向量存储失败: {str(e)}')
            return False