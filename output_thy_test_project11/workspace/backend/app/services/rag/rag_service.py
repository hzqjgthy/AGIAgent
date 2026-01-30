import os
from typing import List, Dict, Any, Optional
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain_community.llms import OpenAI
from llama_index import VectorStoreIndex, SimpleDirectoryReader
from llama_index.node_parser import SimpleNodeParser
from llama_index.langchain_helpers.text_splitter import TokenTextSplitter
import chromadb
from chromadb.config import Settings
import asyncio
from concurrent.futures import ThreadPoolExecutor

from backend.app.core.config import settings

class RAGService:
    """RAG检索增强生成服务"""
    
    def __init__(self):
        self.embeddings = None
        self.vector_store = None
        self.qa_chain = None
        self.text_splitter = None
        self.executor = ThreadPoolExecutor(max_workers=4)
        self._initialize()
    
    def _initialize(self):
        """初始化RAG服务"""
        try:
            # 初始化embedding模型
            self.embeddings = HuggingFaceEmbeddings(
                model_name='sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2',
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
            
            # 初始化文本分割器
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=500,
                chunk_overlap=50,
                length_function=len,
                separators=['\n\n', '\n', '。', '！', '？', '.', '!', '?', ' ', '']
            )
            
            # 初始化向量数据库
            os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
            self.vector_store = Chroma(
                persist_directory=settings.CHROMA_PERSIST_DIR,
                embedding_function=self.embeddings,
                collection_name='customer_service_kb'
            )
            
            print('RAG服务初始化成功')
        except Exception as e:
            print(f'RAG服务初始化失败: {str(e)}')
    
    async def add_documents(self, texts: List[str], metadatas: List[Dict[str, Any]]) -> List[str]:
        """添加文档到向量数据库"""
        try:
            # 分割文本
            chunks = []
            chunk_metadatas = []
            
            for i, text in enumerate(texts):
                text_chunks = self.text_splitter.split_text(text)
                chunks.extend(text_chunks)
                chunk_metadatas.extend([metadatas[i]] * len(text_chunks))
            
            # 添加到向量数据库
            loop = asyncio.get_event_loop()
            ids = await loop.run_in_executor(
                self.executor,
                lambda: self.vector_store.add_texts(chunks, chunk_metadatas)
            )
            
            return ids
        except Exception as e:
            print(f'添加文档失败: {str(e)}')
            return []
    
    async def similarity_search(self, query: str, k: int = 5, filter_dict: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """相似性搜索"""
        try:
            loop = asyncio.get_event_loop()
            
            if filter_dict:
                results = await loop.run_in_executor(
                    self.executor,
                    lambda: self.vector_store.similarity_search(
                        query, 
                        k=k, 
                        filter=filter_dict
                    )
                )
            else:
                results = await loop.run_in_executor(
                    self.executor,
                    lambda: self.vector_store.similarity_search(query, k=k)
                )
            
            # 转换结果格式
            documents = []
            for doc in results:
                documents.append({
                    'content': doc.page_content,
                    'metadata': doc.metadata
                })
            
            return documents
        except Exception as e:
            print(f'相似性搜索失败: {str(e)}')
            return []
    
    async def similarity_search_with_score(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """带分数的相似性搜索"""
        try:
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                self.executor,
                lambda: self.vector_store.similarity_search_with_score(query, k=k)
            )
            
            documents = []
            for doc, score in results:
                documents.append({
                    'content': doc.page_content,
                    'metadata': doc.metadata,
                    'score': float(score)
                })
            
            return documents
        except Exception as e:
            print(f'带分数搜索失败: {str(e)}')
            return []
    
    async def generate_answer(self, query: str, context_docs: List[Dict[str, Any]], conversation_history: List[Dict] = None) -> str:
        """基于检索上下文生成答案"""
        try:
            # 构建上下文
            context = '\n\n'.join([doc['content'] for doc in context_docs])
            
            # 构建提示词
            prompt_template = PromptTemplate(
                input_variables=['context', 'question', 'history'],
                template="""你是一个专业的客服助手。请根据以下知识库内容回答用户问题。

知识库内容：
{context}

对话历史：
{history}

用户问题：{question}

请基于知识库内容提供准确、友好的回答。如果知识库中没有相关信息，请诚实告知用户。"""
            )
            
            # 格式化对话历史
            history_text = ''
            if conversation_history:
                history_text = '\n'.join([
                    f"{msg['role']}: {msg['content']}" 
                    for msg in conversation_history[-5:]  # 只使用最近5轮对话
                ])
            
            # 使用LLM生成答案（这里简化处理，实际应该使用配置的LLM）
            # 由于没有实际的API key，这里返回一个基于上下文的简单回答
            if context_docs:
                answer = f'根据知识库，{context_docs[0]["content"][:200]}...'
            else:
                answer = '抱歉，我在知识库中没有找到相关信息。您可以尝试换个问法或联系人工客服。'
            
            return answer
        except Exception as e:
            print(f'生成答案失败: {str(e)}')
            return '抱歉，生成答案时出现错误，请稍后重试。'
    
    async def delete_documents(self, ids: List[str]) -> bool:
        """删除文档"""
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                self.executor,
                lambda: self.vector_store.delete(ids)
            )
            return True
        except Exception as e:
            print(f'删除文档失败: {str(e)}')
            return False
    
    async def get_document_count(self) -> int:
        """获取文档数量"""
        try:
            loop = asyncio.get_event_loop()
            count = await loop.run_in_executor(
                self.executor,
                lambda: self.vector_store._collection.count()
            )
            return count
        except Exception as e:
            print(f'获取文档数量失败: {str(e)}')
            return 0

# 创建全局RAG服务实例
rag_service = RAGService()