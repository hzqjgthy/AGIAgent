"""
RAG检索增强生成服务
负责向量检索和答案生成
"""
from typing import List, Dict, Any, Optional, Tuple
from langchain.prompts import PromptTemplate
from langchain.llms import OpenAI
from langchain.chains import LLMChain
import logging
from .vector_store import vector_store
from .document_processor import document_processor
from ...core.config import settings

logger = logging.getLogger(__name__)


class RAGService:
    """RAG检索增强生成服务类"""
    
    def __init__(self):
        """初始化RAG服务"""
        self.vector_store = vector_store
        self.prompt_template = self._create_prompt_template()
        self.llm = self._initialize_llm()
    
    def _create_prompt_template(self) -> PromptTemplate:
        """创建提示模板"""
        template = """你是一个专业的客服助手。请根据以下检索到的相关信息来回答用户的问题。

相关信息：
{context}

用户问题：{question}

请基于以上信息提供准确、友好的回答。如果检索到的信息不足以回答问题，请诚实地说明。

回答："""
        
        return PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )
    
    def _initialize_llm(self):
        """初始化LLM"""
        try:
            if settings.OPENAI_API_KEY:
                return OpenAI(
                    openai_api_key=settings.OPENAI_API_KEY,
                    openai_api_base=settings.OPENAI_API_BASE,
                    model_name=settings.OPENAI_MODEL,
                    temperature=0.7
                )
            else:
                logger.warning("未配置OpenAI API密钥，使用模拟模式")
                return None
        except Exception as e:
            logger.error(f"初始化LLM失败: {str(e)}")
            return None
    
    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        score_threshold: float = 0.7,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        检索相关文档
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            score_threshold: 相似度阈值
            filters: 过滤条件
            
        Returns:
            检索结果列表
        """
        try:
            results = self.vector_store.similarity_search(
                query=query,
                n_results=top_k,
                filter_dict=filters
            )
            
            # 过滤低相似度结果
            filtered_results = [
                r for r in results 
                if r.get('similarity', 0) >= score_threshold
            ]
            
            logger.info(f"检索到 {len(filtered_results)} 个相关文档（原始: {len(results)}）")
            return filtered_results
            
        except Exception as e:
            logger.error(f"检索失败: {str(e)}")
            return []
    
    def retrieve_with_score(
        self,
        query: str,
        top_k: int = 5
    ) -> List[Tuple[Dict[str, Any], float]]:
        """
        带分数的检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            (结果, 相似度分数)元组列表
        """
        try:
            return self.vector_store.similarity_search_with_score(
                query=query,
                n_results=top_k,
                score_threshold=settings.SIMILARITY_THRESHOLD
            )
        except Exception as e:
            logger.error(f"带分数检索失败: {str(e)}")
            return []
    
    def generate_answer(
        self,
        query: str,
        context_docs: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        生成答案
        
        Args:
            query: 用户问题
            context_docs: 检索到的上下文文档
            chat_history: 聊天历史
            
        Returns:
            生成的答案
        """
        try:
            # 如果没有配置LLM，使用模拟响应
            if not self.llm:
                return self._generate_mock_answer(query, context_docs)
            
            # 构建上下文
            context = self._build_context(context_docs)
            
            # 添加历史对话上下文
            if chat_history:
                history_context = self._build_history_context(chat_history)
                query = f"{history_context}\n当前问题：{query}"
            
            # 生成回答
            chain = LLMChain(llm=self.llm, prompt=self.prompt_template)
            answer = chain.run(context=context, question=query)
            
            logger.info(f"成功生成答案，长度: {len(answer)}")
            return answer.strip()
            
        except Exception as e:
            logger.error(f"生成答案失败: {str(e)}")
            return self._generate_fallback_answer(query, context_docs)
    
    def _build_context(self, docs: List[Dict[str, Any]]) -> str:
        """构建上下文字符串"""
        if not docs:
            return "没有找到相关信息。"
        
        context_parts = []
        for i, doc in enumerate(docs, 1):
            content = doc.get('content', '')
            metadata = doc.get('metadata', {})
            source = metadata.get('filename', metadata.get('source', '未知来源'))
            
            context_parts.append(
                f"[来源 {i}] {source}\n{content}\n"
            )
        
        return "\n".join(context_parts)
    
    def _build_history_context(self, history: List[Dict[str, Any]]) -> str:
        """构建历史对话上下文"""
        if not history:
            return ""
        
        history_parts = ["对话历史："]
        for msg in history[-5:]:  # 只取最近5条
            role = msg.get('role', '')
            content = msg.get('content', '')
            if role == 'user':
                history_parts.append(f"用户：{content}")
            elif role == 'assistant':
                history_parts.append(f"助手：{content}")
        
        return "\n".join(history_parts)
    
    def _generate_mock_answer(
        self,
        query: str,
        docs: List[Dict[str, Any]]
    ) -> str:
        """生成模拟答案（用于没有LLM的情况）"""
        if not docs:
            return f"关于您的问题'{query}'，我在知识库中没有找到相关信息。请尝试换个说法或联系人工客服。"
        
        # 返回最相关的文档内容
        best_doc = docs[0]
        content = best_doc.get('content', '')
        source = best_doc.get('metadata', {}).get('filename', '未知来源')
        
        return f"根据知识库信息（来源：{source}），{content}\n\n（注：这是基于检索结果的回答，实际应用中会使用LLM生成更自然的回复）"
    
    def _generate_fallback_answer(
        self,
        query: str,
        docs: List[Dict[str, Any]]
    ) -> str:
        """生成回退答案（用于生成失败的情况）"""
        if docs:
            return f"抱歉，生成回答时出现错误。但我找到了以下相关信息：\n\n" + \
                   "\n\n".join([doc.get('content', '') for doc in docs[:3]])
        else:
            return "抱歉，我没有找到相关信息来回答您的问题，请尝试联系人工客服。"
    
    def query(
        self,
        question: str,
        top_k: int = 5,
        chat_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        完整的RAG查询流程：检索 + 生成
        
        Args:
            question: 用户问题
            top_k: 检索结果数量
            chat_history: 聊天历史
            
        Returns:
            包含答案和来源的字典
        """
        try:
            # 检索相关文档
            retrieved_docs = self.retrieve(
                query=question,
                top_k=top_k
            )
            
            # 生成答案
            answer = self.generate_answer(
                query=question,
                context_docs=retrieved_docs,
                chat_history=chat_history
            )
            
            # 提取来源信息
            sources = []
            for doc in retrieved_docs:
                metadata = doc.get('metadata', {})
                sources.append({
                    'filename': metadata.get('filename', '未知'),
                    'page': metadata.get('page_number', metadata.get('page', 'N/A')),
                    'similarity': doc.get('similarity', 0)
                })
            
            return {
                'answer': answer,
                'sources': sources,
                'retrieved_count': len(retrieved_docs),
                'query': question
            }
            
        except Exception as e:
            logger.error(f"RAG查询失败: {str(e)}")
            return {
                'answer': '抱歉，查询过程中出现错误。',
                'sources': [],
                'retrieved_count': 0,
                'query': question
            }
    
    def add_knowledge(
        self,
        texts: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> bool:
        """
        添加知识到向量存储
        
        Args:
            texts: 文本列表
            metadatas: 元数据列表
            ids: ID列表（可选）
            
        Returns:
            是否添加成功
        """
        try:
            import uuid
            if not ids:
                ids = [str(uuid.uuid4()) for _ in texts]
            
            return self.vector_store.add_documents(
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )
        except Exception as e:
            logger.error(f"添加知识失败: {str(e)}")
            return False
    
    def delete_knowledge(self, ids: List[str]) -> bool:
        """删除知识"""
        return self.vector_store.delete_documents(ids)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取RAG统计信息"""
        return self.vector_store.get_collection_stats()


# 创建全局RAG服务实例
rag_service = RAGService()