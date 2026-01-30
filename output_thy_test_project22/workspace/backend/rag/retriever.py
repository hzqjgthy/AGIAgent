"""
RAG检索器
实现文档检索和上下文增强
"""

from typing import List, Dict, Any, Optional
import logging
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.chains import RetrievalQA
from langchain_community.llms import OpenAI
from langchain.prompts import PromptTemplate

from app.core.config import settings
from .vector_store import get_vector_store

logger = logging.getLogger(__name__)


class RAGRetriever:
    """RAG检索器"""
    
    def __init__(self):
        """初始化RAG检索器"""
        self.vector_store = get_vector_store()
        self.embeddings = self._init_embeddings()
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
        )
        self.llm = self._init_llm()
        
        logger.info("RAG检索器初始化完成")
    
    def _init_embeddings(self):
        """初始化嵌入模型"""
        try:
            embeddings = OpenAIEmbeddings(
                openai_api_key=settings.OPENAI_API_KEY,
                openai_api_base=settings.OPENAI_API_BASE,
                model=settings.EMBEDDING_MODEL
            )
            return embeddings
        except Exception as e:
            logger.error(f"初始化嵌入模型失败: {str(e)}")
            # 返回一个模拟的嵌入模型用于开发测试
            return MockEmbeddings()
    
    def _init_llm(self):
        """初始化LLM"""
        try:
            llm = OpenAI(
                openai_api_key=settings.OPENAI_API_KEY,
                openai_api_base=settings.OPENAI_API_BASE,
                model=settings.LLM_MODEL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS
            )
            return llm
        except Exception as e:
            logger.error(f"初始化LLM失败: {str(e)}")
            return MockLLM()
    
    def index_document(
        self,
        content: str,
        metadata: Dict[str, Any],
        doc_id: str
    ) -> bool:
        """
        索引文档
        
        Args:
            content: 文档内容
            metadata: 元数据
            doc_id: 文档ID
            
        Returns:
            是否成功
        """
        try:
            # 分割文档
            chunks = self.text_splitter.split_text(content)
            
            # 为每个chunk创建元数据
            metadatas = [metadata.copy() for _ in chunks]
            for i, meta in enumerate(metadatas):
                meta['chunk_index'] = i
                meta['total_chunks'] = len(chunks)
            
            # 创建chunk IDs
            chunk_ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
            
            # 添加到向量存储
            # 注意：这里需要先获取embeddings
            if hasattr(self.embeddings, 'embed_documents'):
                embeddings_list = self.embeddings.embed_documents(chunks)
                # 使用ChromaDB直接添加
                self.vector_store.add_documents(
                    documents=chunks,
                    metadatas=metadatas,
                    ids=chunk_ids
                )
            
            logger.info(f"成功索引文档 {doc_id}，共 {len(chunks)} 个chunk")
            return True
            
        except Exception as e:
            logger.error(f"索引文档失败: {str(e)}")
            return False
    
    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filter: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        检索相关文档
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            filter: 过滤条件
            
        Returns:
            检索结果列表
        """
        try:
            results = self.vector_store.search(
                query=query,
                top_k=top_k,
                filter=filter
            )
            
            logger.info(f"检索到 {len(results)} 个相关文档")
            return results
            
        except Exception as e:
            logger.error(f"检索失败: {str(e)}")
            return []
    
    def generate_answer(
        self,
        query: str,
        context: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        基于检索上下文生成答案
        
        Args:
            query: 用户查询
            context: 检索到的上下文
            chat_history: 对话历史
            
        Returns:
            生成的答案和来源信息
        """
        try:
            # 构建上下文
            context_text = "\n\n".join([
                f"【来源 {i+1}】\n{doc['content']}"
                for i, doc in enumerate(context)
            ])
            
            # 构建提示模板
            prompt_template = PromptTemplate(
                input_variables=["context", "question", "history"],
                template="""你是一个专业的客服助手。请根据以下上下文信息回答用户的问题。

上下文信息：
{context}

对话历史：
{history}

用户问题：{question}

请基于上下文信息提供准确、专业、友好的回答。如果上下文信息不足以回答问题，请诚实说明。

回答："""
            )
            
            # 格式化对话历史
            history_text = ""
            if chat_history:
                history_text = "\n".join([
                    f"{msg['role']}: {msg['content']}"
                    for msg in chat_history[-5:]  # 只使用最近5条历史
                ])
            
            # 生成提示
            prompt = prompt_template.format(
                context=context_text,
                question=query,
                history=history_text
            )
            
            # 调用LLM生成答案
            response = self.llm.predict(prompt)
            
            # 提取来源
            sources = [
                {
                    'content': doc['content'][:200],
                    'metadata': doc.get('metadata', {}),
                    'score': doc.get('score', 0)
                }
                for doc in context
            ]
            
            # 计算置信度（基于检索分数）
            confidence = 0.0
            if context:
                confidence = sum(doc.get('score', 0) for doc in context) / len(context)
            
            return {
                'answer': response,
                'sources': sources,
                'confidence': confidence
            }
            
        except Exception as e:
            logger.error(f"生成答案失败: {str(e)}")
            return {
                'answer': "抱歉，我遇到了一些问题，无法为您提供答案。请稍后再试。",
                'sources': [],
                'confidence': 0.0
            }
    
    def hybrid_search(
        self,
        query: str,
        top_k: int = 5,
        rerank: bool = True
    ) -> List[Dict[str, Any]]:
        """
        混合搜索（语义+关键词）
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            rerank: 是否重排序
            
        Returns:
            检索结果列表
        """
        # 当前实现简单的语义搜索
        # 可以扩展为混合搜索
        results = self.retrieve(query, top_k=top_k * 2)
        
        if rerank and len(results) > top_k:
            # 简单的重排序逻辑（可以替换为更复杂的reranker）
            results = sorted(results, key=lambda x: x.get('score', 0), reverse=True)
            results = results[:top_k]
        
        return results


class MockEmbeddings:
    """模拟嵌入模型（用于开发测试）"""
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """模拟文档嵌入"""
        # 返回固定长度的随机向量
        import random
        return [
            [random.random() for _ in range(settings.EMBEDDING_DIMENSION)]
            for _ in texts
        ]
    
    def embed_query(self, text: str) -> List[float]:
        """模拟查询嵌入"""
        import random
        return [random.random() for _ in range(settings.EMBEDDING_DIMENSION)]


class MockLLM:
    """模拟LLM（用于开发测试）"""
    
    def predict(self, prompt: str) -> str:
        """模拟LLM预测"""
        return "这是一个模拟的回答。实际部署时需要配置真实的LLM API。"


# 全局单例
_rag_retriever: Optional[RAGRetriever] = None


def get_rag_retriever() -> RAGRetriever:
    """获取RAG检索器单例"""
    global _rag_retriever
    if _rag_retriever is None:
        _rag_retriever = RAGRetriever()
    return _rag_retriever