from typing import List, Dict, Any, Optional
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader, UnstructuredMarkdownLoader
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.chains import RetrievalQA
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from app.core.config import settings
from loguru import logger
import chromadb
from chromadb.config import Settings as ChromaSettings
import os
from pathlib import Path


class RAGService:
    def __init__(self):
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_API_BASE,
            model=settings.OPENAI_EMBEDDING_MODEL
        )
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_API_BASE,
            model=settings.OPENAI_MODEL,
            temperature=0.7
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
        )
        self._init_chroma_client()
    
    def _init_chroma_client(self):
        """初始化ChromaDB客户端"""
        try:
            self.chroma_client = chromadb.HttpClient(
                host=settings.CHROMA_HOST,
                port=settings.CHROMA_PORT
            )
            logger.info(f'ChromaDB客户端初始化成功: {settings.CHROMA_HOST}:{settings.CHROMA_PORT}')
        except Exception as e:
            logger.error(f'ChromaDB客户端初始化失败: {str(e)}')
            raise
    
    def load_document(self, file_path: str) -> List[Any]:
        """加载文档"""
        try:
            file_extension = Path(file_path).suffix.lower()
            
            if file_extension == '.pdf':
                loader = PyPDFLoader(file_path)
            elif file_extension == '.txt':
                loader = TextLoader(file_path, encoding='utf-8')
            elif file_extension == '.md':
                loader = UnstructuredMarkdownLoader(file_path)
            else:
                raise ValueError(f'不支持的文件格式: {file_extension}')
            
            documents = loader.load()
            logger.info(f'成功加载文档: {file_path}, 页数/段落数: {len(documents)}')
            return documents
            
        except Exception as e:
            logger.error(f'加载文档失败: {str(e)}')
            raise
    
    def split_documents(self, documents: List[Any]) -> List[Any]:
        """分割文档"""
        try:
            chunks = self.text_splitter.split_documents(documents)
            logger.info(f'文档分割完成, 共 {len(chunks)} 个文本块')
            return chunks
        except Exception as e:
            logger.error(f'文档分割失败: {str(e)}')
            raise
    
    def create_vector_store(self, chunks: List[Any], collection_name: str) -> bool:
        """创建向量存储"""
        try:
            # 检查集合是否已存在
            existing_collections = [col.name for col in self.chroma_client.list_collections()]
            
            if collection_name in existing_collections:
                logger.info(f'集合 {collection_name} 已存在, 将添加新文档')
                vector_store = Chroma(
                    client=self.chroma_client,
                    collection_name=collection_name,
                    embedding_function=self.embeddings
                )
                vector_store.add_documents(chunks)
            else:
                logger.info(f'创建新集合: {collection_name}')
                vector_store = Chroma.from_documents(
                    documents=chunks,
                    embedding=self.embeddings,
                    client=self.chroma_client,
                    collection_name=collection_name
                )
            
            logger.info(f'向量存储创建成功, 集合名: {collection_name}')
            return True
            
        except Exception as e:
            logger.error(f'创建向量存储失败: {str(e)}')
            raise
    
    def get_vector_store(self, collection_name: str) -> Chroma:
        """获取向量存储实例"""
        try:
            vector_store = Chroma(
                client=self.chroma_client,
                collection_name=collection_name,
                embedding_function=self.embeddings
            )
            return vector_store
        except Exception as e:
            logger.error(f'获取向量存储失败: {str(e)}')
            raise
    
    def similarity_search(self, query: str, collection_name: str, k: int = 5) -> List[Dict[str, Any]]:
        """相似性搜索"""
        try:
            vector_store = self.get_vector_store(collection_name)
            results = vector_store.similarity_search_with_score(query, k=k)
            
            formatted_results = []
            for doc, score in results:
                formatted_results.append({
                    'content': doc.page_content,
                    'metadata': doc.metadata,
                    'score': float(score)
                })
            
            logger.info(f'检索到 {len(formatted_results)} 个相关文档')
            return formatted_results
            
        except Exception as e:
            logger.error(f'相似性搜索失败: {str(e)}')
            raise
    
    def create_qa_chain(self, collection_name: str) -> RetrievalQA:
        """创建问答链"""
        try:
            vector_store = self.get_vector_store(collection_name)
            retriever = vector_store.as_retriever(
                search_kwargs={'k': settings.TOP_K_RETRIEVAL}
            )
            
            # 自定义提示模板
            template = """你是一个专业的客服助手。请基于以下已知信息回答用户的问题。
如果无法从已知信息中得到答案，请说不知道，不要试图编造答案。

已知信息:
{context}

问题: {question}

请用中文提供准确、专业的回答。
"""
            
            prompt = PromptTemplate(
                template=template,
                input_variables=['context', 'question']
            )
            
            qa_chain = RetrievalQA.from_chain_type(
                llm=self.llm,
                chain_type='stuff',
                retriever=retriever,
                return_source_documents=True,
                chain_type_kwargs={'prompt': prompt}
            )
            
            return qa_chain
            
        except Exception as e:
            logger.error(f'创建问答链失败: {str(e)}')
            raise
    
    async def answer_question(self, question: str, collection_name: str) -> Dict[str, Any]:
        """回答问题"""
        try:
            qa_chain = self.create_qa_chain(collection_name)
            
            # 执行问答
            result = await qa_chain.ainvoke({'query': question})
            
            # 提取来源文档
            source_documents = result.get('source_documents', [])
            sources = []
            for doc in source_documents:
                sources.append({
                    'content': doc.page_content,
                    'metadata': doc.metadata
                })
            
            response = {
                'answer': result.get('result', ''),
                'sources': sources,
                'question': question
            }
            
            logger.info(f'问答完成, 问题: {question[:50]}...')
            return response
            
        except Exception as e:
            logger.error(f'回答问题失败: {str(e)}')
            raise
    
    def delete_collection(self, collection_name: str) -> bool:
        """删除集合"""
        try:
            self.chroma_client.delete_collection(collection_name)
            logger.info(f'集合 {collection_name} 已删除')
            return True
        except Exception as e:
            logger.error(f'删除集合失败: {str(e)}')
            raise
    
    def get_collection_info(self, collection_name: str) -> Dict[str, Any]:
        """获取集合信息"""
        try:
            collection = self.chroma_client.get_collection(collection_name)
            return {
                'name': collection.name,
                'count': collection.count(),
                'metadata': collection.metadata
            }
        except Exception as e:
            logger.error(f'获取集合信息失败: {str(e)}')
            raise


# 全局RAG服务实例
rag_service = RAGService()