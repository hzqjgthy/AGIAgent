from langchain.vectorstores import Chroma
from langchain.embeddings import HuggingFaceEmbeddings
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.docstore.document import Document as LangchainDocument
from typing import List, Dict, Any, Optional
from loguru import logger
import os
from config import settings

class VectorRetriever:
    '''向量检索器'''
    
    def __init__(self):
        '''初始化向量检索器'''
        self.embeddings = HuggingFaceEmbeddings(
            model_name='sentence-transformers/all-MiniLM-L6-v2',
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # 确保持久化目录存在
        os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
        
        # 初始化向量数据库
        self.vectorstore = Chroma(
            persist_directory=settings.CHROMA_PERSIST_DIR,
            embedding_function=self.embeddings,
            collection_name='documents'
        )
        
        # 文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=['\n\n', '\n', '。', '！', '？', '.', '!', '?', ' ', '']
        )
        
        logger.info('向量检索器初始化完成')
    
    async def add_documents(
        self, 
        texts: List[str], 
        metadatas: Optional[List[Dict[str, Any]]] = None
    ) -> List[str]:
        '''添加文档到向量数据库
        
        Args:
            texts: 文本列表
            metadatas: 元数据列表
            
        Returns:
            文档ID列表
        '''
        try:
            # 创建LangChain文档对象
            documents = [
                LangchainDocument(page_content=text, metadata=meta or {})
                for text, meta in zip(texts, metadatas or [{}]*len(texts))
            ]
            
            # 添加到向量数据库
            ids = self.vectorstore.add_documents(documents)
            logger.info(f'成功添加 {len(ids)} 个文档块到向量数据库')
            return ids
            
        except Exception as e:
            logger.error(f'添加文档到向量数据库失败: {str(e)}')
            raise
    
    async def similarity_search(
        self, 
        query: str, 
        k: int = settings.TOP_K,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[LangchainDocument]:
        '''相似度搜索
        
        Args:
            query: 查询文本
            k: 返回结果数量
            filter_dict: 过滤条件
            
        Returns:
            相关文档列表
        '''
        try:
            if filter_dict:
                results = self.vectorstore.similarity_search(
                    query, 
                    k=k, 
                    filter=filter_dict
                )
            else:
                results = self.vectorstore.similarity_search(query, k=k)
            
            logger.info(f'检索到 {len(results)} 个相关文档块')
            return results
            
        except Exception as e:
            logger.error(f'向量检索失败: {str(e)}')
            return []
    
    async def similarity_search_with_score(
        self, 
        query: str, 
        k: int = settings.TOP_K
    ) -> List[tuple[LangchainDocument, float]]:
        '''带分数的相似度搜索
        
        Args:
            query: 查询文本
            k: 返回结果数量
            
        Returns:
            (文档, 分数)元组列表
        '''
        try:
            results = self.vectorstore.similarity_search_with_score(query, k=k)
            logger.info(f'检索到 {len(results)} 个相关文档块(带分数)')
            return results
            
        except Exception as e:
            logger.error(f'向量检索(带分数)失败: {str(e)}')
            return []
    
    async def delete_documents(self, ids: List[str]) -> bool:
        '''删除文档
        
        Args:
            ids: 文档ID列表
            
        Returns:
            是否删除成功
        '''
        try:
            self.vectorstore.delete(ids)
            logger.info(f'成功删除 {len(ids)} 个文档')
            return True
            
        except Exception as e:
            logger.error(f'删除文档失败: {str(e)}')
            return False
    
    def split_text(self, text: str) -> List[str]:
        '''分割文本
        
        Args:
            text: 输入文本
            
        Returns:
            分割后的文本列表
        '''
        try:
            chunks = self.text_splitter.split_text(text)
            logger.info(f'文本分割完成，共 {len(chunks)} 个块')
            return chunks
            
        except Exception as e:
            logger.error(f'文本分割失败: {str(e)}')
            return [text]

# 创建全局实例
vector_retriever = VectorRetriever()