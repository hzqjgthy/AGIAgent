'''
RAG检索增强生成服务
'''
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import OpenAIEmbeddings
from langchain_community.document_loaders import (
    PyPDFLoader, 
    TextLoader, 
    Docx2txtLoader
)
from langchain.chains import RetrievalQA
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from typing import List, Dict, Optional, Any
from loguru import logger
import chromadb
from chromadb.config import Settings
import os
from config import settings

class RAGService:
    '''RAG检索增强生成服务类'''
    
    def __init__(self):
        self.embeddings = None
        self.vector_store = None
        self.qa_chain = None
        self.text_splitter = None
        self.llm = None
        self.chroma_client = None
        
    async def initialize(self):
        '''初始化RAG服务'''
        try:
            # 初始化OpenAI embeddings
            self.embeddings = OpenAIEmbeddings(
                openai_api_key=settings.OPENAI_API_KEY,
                openai_api_base=settings.OPENAI_API_BASE,
                model=settings.OPENAI_EMBEDDING_MODEL
            )
            
            # 初始化Chroma客户端
            self.chroma_client = chromadb.HttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT
            )
            
            # 初始化文本分割器
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP,
                length_function=len,
                separators=['\n\n', '\n', '。', '！', '？', '；', ' ', '']
            )
            
            # 初始化LLM
            self.llm = ChatOpenAI(
                openai_api_key=settings.OPENAI_API_KEY,
                openai_api_base=settings.OPENAI_API_BASE,
                model=settings.OPENAI_MODEL,
                temperature=settings.TEMPERATURE,
                max_tokens=settings.MAX_TOKENS
            )
            
            logger.info('✅ RAG服务初始化成功')
            
        except Exception as e:
            logger.error(f'❌ RAG服务初始化失败: {str(e)}')
            raise
            
    async def load_document(self, file_path: str, knowledge_base_id: int) -> List[Dict]:
        '''加载文档并进行分割'''
        try:
            # 根据文件类型选择加载器
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext == '.pdf':
                loader = PyPDFLoader(file_path)
            elif file_ext == '.txt':
                loader = TextLoader(file_path, encoding='utf-8')
            elif file_ext == '.docx':
                loader = Docx2txtLoader(file_path)
            else:
                raise ValueError(f'不支持的文件类型: {file_ext}')
            
            # 加载文档
            documents = loader.load()
            
            # 分割文档
            chunks = self.text_splitter.split_documents(documents)
            
            # 添加元数据
            for i, chunk in enumerate(chunks):
                chunk.metadata.update({
                    'knowledge_base_id': knowledge_base_id,
                    'chunk_id': f'{knowledge_base_id}_{i}',
                    'source': os.path.basename(file_path)
                })
            
            logger.info(f'文档加载成功: {file_path}, 分割成 {len(chunks)} 个片段')
            return chunks
            
        except Exception as e:
            logger.error(f'文档加载失败: {str(e)}')
            raise
            
    async def create_collection(self, collection_name: str) -> bool:
        '''创建向量数据库集合'''
        try:
            # 检查集合是否已存在
            collections = self.chroma_client.list_collections()
            for coll in collections:
                if coll.name == collection_name:
                    logger.info(f'集合 {collection_name} 已存在')
                    return True
            
            # 创建新集合
            self.vector_store = Chroma(
                client=self.chroma_client,
                collection_name=collection_name,
                embedding_function=self.embeddings
            )
            
            logger.info(f'✅ 集合 {collection_name} 创建成功')
            return True
            
        except Exception as e:
            logger.error(f'创建集合失败: {str(e)}')
            return False
            
    async def add_documents(self, chunks: List, collection_name: str) -> bool:
        '''添加文档到向量数据库'''
        try:
            # 获取或创建向量存储
            self.vector_store = Chroma(
                client=self.chroma_client,
                collection_name=collection_name,
                embedding_function=self.embeddings
            )
            
            # 添加文档
            self.vector_store.add_documents(chunks)
            
            logger.info(f'✅ 成功添加 {len(chunks)} 个文档片段到集合 {collection_name}')
            return True
            
        except Exception as e:
            logger.error(f'添加文档失败: {str(e)}')
            return False
            
    async def search(self, query: str, collection_name: str, top_k: int = 5) -> List[Dict]:
        '''语义搜索'''
        try:
            # 获取向量存储
            self.vector_store = Chroma(
                client=self.chroma_client,
                collection_name=collection_name,
                embedding_function=self.embeddings
            )
            
            # 相似度搜索
            results = self.vector_store.similarity_search_with_score(
                query, 
                k=top_k
            )
            
            # 格式化结果
            formatted_results = []
            for doc, score in results:
                formatted_results.append({
                    'content': doc.page_content,
                    'metadata': doc.metadata,
                    'score': float(score)
                })
            
            logger.info(f'搜索完成，找到 {len(formatted_results)} 个相关片段')
            return formatted_results
            
        except Exception as e:
            logger.error(f'搜索失败: {str(e)}')
            return []
            
    async def generate_answer(self, query: str, context: List[str], conversation_history: List[Dict] = None) -> str:
        '''生成回答'''
        try:
            # 构建上下文
            context_text = '\n\n'.join([f'【参考{i+1}】{doc}' for i, doc in enumerate(context)])
            
            # 构建提示词
            prompt_template = PromptTemplate(
                template='''你是一个专业的智能客服助手。请根据以下参考信息回答用户的问题。

参考信息：
{context}

用户问题：{question}

请提供准确、友好、专业的回答。如果参考信息中没有相关内容，请诚实地告诉用户你不知道，不要编造信息。

回答：''',
                input_variables=['context', 'question']
            )
            
            # 格式化提示词
            prompt = prompt_template.format(
                context=context_text,
                question=query
            )
            
            # 生成回答
            response = await self.llm.ainvoke(prompt)
            
            return response.content
            
        except Exception as e:
            logger.error(f'生成回答失败: {str(e)}')
            return '抱歉，我遇到了一些问题，请稍后再试。'
            
    async def delete_collection(self, collection_name: str) -> bool:
        '''删除集合'''
        try:
            self.chroma_client.delete_collection(collection_name)
            logger.info(f'集合 {collection_name} 已删除')
            return True
        except Exception as e:
            logger.error(f'删除集合失败: {str(e)}')
            return False
            
    async def cleanup(self):
        '''清理资源'''
        try:
            if self.chroma_client:
                self.chroma_client.close()
            logger.info('RAG服务资源已清理')
        except Exception as e:
            logger.error(f'清理资源失败: {str(e)}')