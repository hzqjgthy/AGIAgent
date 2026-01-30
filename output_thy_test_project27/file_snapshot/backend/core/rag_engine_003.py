"""
RAG（检索增强生成）引擎模块
实现向量检索和文档索引功能
"""

from typing import List, Dict, Any, Optional
try:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
except ImportError:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
try:
    from langchain.docstore.document import Document
except ImportError:
    from langchain_core.documents import Document
import chromadb
from chromadb.config import Settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RAGEngine:
    """RAG检索增强生成引擎"""
    
    def __init__(self, persist_directory: str = "./data/chroma"):
        """
        初始化RAG引擎
        
        Args:
            persist_directory: 向量数据库持久化目录
        """
        self.persist_directory = persist_directory
        
        # 初始化嵌入模型（使用中文优化的模型）
        self.embeddings = HuggingFaceEmbeddings(
            model_name="shibing624/text2vec-base-chinese",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # 初始化向量数据库
        self.vector_store = None
        self._init_vector_store()
        
        # 文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            length_function=len,
            separators=["\n\n", "\n", "。", "！", "？", "；", " ", ""]
        )
        
    def _init_vector_store(self):
        """初始化或加载向量数据库"""
        try:
            client = chromadb.PersistentClient(path=self.persist_directory)
            self.vector_store = Chroma(
                client=client,
                collection_name="knowledge_base",
                embedding_function=self.embeddings,
            )
            logger.info("向量数据库初始化成功")
        except Exception as e:
            logger.error(f"向量数据库初始化失败: {str(e)}")
            raise
    
    def add_documents(self, texts: List[str], metadatas: List[Dict[str, Any]] = None) -> bool:
        """
        添加文档到向量数据库
        
        Args:
            texts: 文档文本列表
            metadatas: 文档元数据列表
            
        Returns:
            是否添加成功
        """
        try:
            # 创建Document对象
            documents = []
            for i, text in enumerate(texts):
                metadata = metadatas[i] if metadatas else {}
                doc = Document(page_content=text, metadata=metadata)
                documents.append(doc)
            
            # 分割文档
            split_docs = self.text_splitter.split_documents(documents)
            logger.info(f"文档分割完成，共 {len(split_docs)} 个片段")
            
            # 添加到向量数据库
            self.vector_store.add_documents(split_docs)
            logger.info("文档添加成功")
            return True
            
        except Exception as e:
            logger.error(f"添加文档失败: {str(e)}")
            return False
    
    def similarity_search(self, query: str, k: int = 5) -> List[Document]:
        """
        相似度搜索
        
        Args:
            query: 查询文本
            k: 返回结果数量
            
        Returns:
            相似文档列表
        """
        try:
            results = self.vector_store.similarity_search(query, k=k)
            logger.info(f"检索到 {len(results)} 个相关文档")
            return results
        except Exception as e:
            logger.error(f"相似度搜索失败: {str(e)}")
            return []
    
    def similarity_search_with_score(self, query: str, k: int = 5) -> List[tuple]:
        """
        带分数的相似度搜索
        
        Args:
            query: 查询文本
            k: 返回结果数量
            
        Returns:
            (文档, 分数)元组列表
        """
        try:
            results = self.vector_store.similarity_search_with_score(query, k=k)
            logger.info(f"检索到 {len(results)} 个相关文档（含分数）")
            return results
        except Exception as e:
            logger.error(f"带分数的相似度搜索失败: {str(e)}")
            return []
    
    def delete_collection(self):
        """删除当前集合"""
        try:
            self.vector_store.delete_collection()
            logger.info("集合删除成功")
        except Exception as e:
            logger.error(f"删除集合失败: {str(e)}")
    
    def get_collection_count(self) -> int:
        """获取集合中的文档数量"""
        try:
            return self.vector_store._collection.count()
        except:
            return 0