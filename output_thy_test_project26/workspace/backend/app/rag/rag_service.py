from typing import List, Dict, Any, Optional
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.docstore.document import Document
from ..core.config import settings
import chromadb
from loguru import logger

class RAGService:
    """RAG检索增强生成服务"""
    
    def __init__(self):
        self.embedding_model = OpenAIEmbeddings(
            openai_api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_EMBEDDING_MODEL
        )
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_MODEL,
            temperature=0.7
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
        )
        self._init_vector_store()
        
    def _init_vector_store(self):
        """初始化向量数据库"""
        try:
            chroma_client = chromadb.PersistentClient(
                path=settings.CHROMA_PERSIST_DIRECTORY
            )
            self.vector_store = Chroma(
                client=chroma_client,
                collection_name='knowledge_base',
                embedding_function=self.embedding_model,
            )
            logger.info('向量数据库初始化成功')
        except Exception as e:
            logger.error(f'向量数据库初始化失败: {str(e)}')
            raise
    
    def add_documents(self, texts: List[str], metadatas: List[Dict[str, Any]]) -> List[str]:
        """添加文档到向量数据库"""
        try:
            # 分割文本
            chunks = []
            chunk_metadatas = []
            
            for i, text in enumerate(texts):
                docs = self.text_splitter.split_text(text)
                chunks.extend(docs)
                chunk_metadatas.extend([metadatas[i]] * len(docs))
            
            # 创建文档对象
            documents = [
                Document(page_content=chunk, metadata=meta)
                for chunk, meta in zip(chunks, chunk_metadatas)
            ]
            
            # 添加到向量数据库
            ids = self.vector_store.add_documents(documents)
            logger.info(f'成功添加 {len(ids)} 个文档块到向量数据库')
            return ids
        except Exception as e:
            logger.error(f'添加文档失败: {str(e)}')
            raise
    
    def similarity_search(self, query: str, k: int = None) -> List[Document]:
        """相似度搜索"""
        try:
            k = k or settings.TOP_K_RESULTS
            results = self.vector_store.similarity_search(query, k=k)
            logger.info(f'检索到 {len(results)} 个相关文档')
            return results
        except Exception as e:
            logger.error(f'相似度搜索失败: {str(e)}')
            raise
    
    def similarity_search_with_score(self, query: str, k: int = None) -> List[tuple]:
        """带分数的相似度搜索"""
        try:
            k = k or settings.TOP_K_RESULTS
            results = self.vector_store.similarity_search_with_score(query, k=k)
            logger.info(f'检索到 {len(results)} 个相关文档（带分数）')
            return results
        except Exception as e:
            logger.error(f'相似度搜索失败: {str(e)}')
            raise
    
    def create_qa_chain(self, retriever_kwargs: Optional[Dict] = None):
        """创建问答链"""
        # 自定义提示模板
        template = '''你是一个专业的客服助手。请基于以下已知信息回答用户的问题。

已知信息:
{context}

用户问题:
{question}

要求:
1. 如果已知信息包含答案，请基于已知信息回答，不要编造。
2. 如果已知信息不包含答案，请礼貌地告知用户你无法回答。
3. 回答要准确、清晰、友好。
4. 必要时可以引用已知信息中的具体内容。

回答:'''
        
        prompt = PromptTemplate(
            template=template,
            input_variables=['context', 'question']
        )
        
        # 创建检索器
        retriever_kwargs = retriever_kwargs or {'k': settings.TOP_K_RESULTS}
        retriever = self.vector_store.as_retriever(**retriever_kwargs)
        
        # 创建QA链
        qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type='stuff',
            retriever=retriever,
            chain_type_kwargs={'prompt': prompt},
            return_source_documents=True
        )
        
        return qa_chain
    
    async def answer_question(self, query: str, conversation_history: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """回答用户问题"""
        try:
            # 获取相关文档
            relevant_docs = self.similarity_search(query)
            
            if not relevant_docs:
                return {
                    'answer': '抱歉，我在知识库中没有找到相关信息。请尝试重新描述您的问题。',
                    'source_documents': [],
                    'used_rag': False
                }
            
            # 构建上下文
            context = '\n\n'.join([doc.page_content for doc in relevant_docs])
            
            # 构建完整提示
            messages = [
                {'role': 'system', 'content': '你是一个专业的客服助手。请基于提供的上下文信息回答用户问题。'}
            ]
            
            if conversation_history:
                messages.extend(conversation_history[-5:])  # 保留最近5轮对话
            
            messages.append({
                'role': 'user',
                'content': f'上下文信息:\n{context}\n\n用户问题:\n{query}'
            })
            
            # 调用LLM
            from langchain_openai import ChatOpenAI
            llm = ChatOpenAI(
                openai_api_key=settings.OPENAI_API_KEY,
                model=settings.OPENAI_MODEL,
                temperature=0.7
            )
            
            response = await llm.ainvoke(messages)
            answer = response.content
            
            logger.info(f'成功生成回答，使用了 {len(relevant_docs)} 个文档块')
            
            return {
                'answer': answer,
                'source_documents': [
                    {
                        'content': doc.page_content[:200],
                        'metadata': doc.metadata
                    }
                    for doc in relevant_docs
                ],
                'used_rag': True
            }
            
        except Exception as e:
            logger.error(f'回答问题时出错: {str(e)}')
            return {
                'answer': '抱歉，处理您的问题时出现了错误。请稍后再试。',
                'source_documents': [],
                'used_rag': False,
                'error': str(e)
            }
    
    def delete_documents(self, ids: List[str]) -> bool:
        """删除文档"""
        try:
            self.vector_store.delete(ids)
            logger.info(f'成功删除 {len(ids)} 个文档')
            return True
        except Exception as e:
            logger.error(f'删除文档失败: {str(e)}')
            return False
    
    def clear_collection(self) -> bool:
        """清空集合"""
        try:
            self.vector_store.delete_collection()
            self._init_vector_store()
            logger.info('成功清空向量数据库')
            return True
        except Exception as e:
            logger.error(f'清空向量数据库失败: {str(e)}')
            return False

# 全局RAG服务实例
rag_service = RAGService()