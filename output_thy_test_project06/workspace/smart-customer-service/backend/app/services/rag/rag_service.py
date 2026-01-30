from typing import List, Dict, Any, Optional
from app.services.rag.vector_store import get_vector_store
from app.services.rag.document_processor import get_document_processor
from app.services.rag.embedding_service import get_embedding_service
from app.core.config import settings
from loguru import logger
import re

class RAGService:
    """RAG（检索增强生成）服务"""
    
    def __init__(self):
        self.vector_store = get_vector_store()
        self.document_processor = get_document_processor()
        self.embedding_service = get_embedding_service()
        self.top_k = settings.RAG_TOP_K
    
    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        检索相关文档
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            filters: 元数据过滤条件
            
        Returns:
            检索到的文档列表
        """
        try:
            top_k = top_k or self.top_k
            
            # 执行向量搜索
            results = self.vector_store.search(
                query=query,
                n_results=top_k,
                filter_dict=filters
            )
            
            # 计算相关性分数并排序
            for result in results:
                if result.get('distance') is not None:
                    # 将距离转换为相似度分数（0-1）
                    result['similarity_score'] = 1 - result['distance']
                else:
                    result['similarity_score'] = 0.5
            
            # 按相似度排序
            results.sort(key=lambda x: x['similarity_score'], reverse=True)
            
            logger.info(f'✅ Retrieved {len(results)} documents for query')
            return results
        except Exception as e:
            logger.error(f'❌ Failed to retrieve documents: {str(e)}')
            return []
    
    def retrieve_with_rerank(
        self,
        query: str,
        top_k: int = 10,
        rerank_top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        检索并重排序（提高准确率）
        
        Args:
            query: 查询文本
            top_k: 初始检索数量
            rerank_top_k: 重排序后返回数量
            
        Returns:
            重排序后的文档列表
        """
        try:
            # 第一阶段：检索更多候选文档
            candidates = self.retrieve(query, top_k=top_k)
            
            if not candidates:
                return []
            
            # 第二阶段：基于语义相似度重排序
            query_embedding = self.embedding_service.get_embeddings(query)
            
            for candidate in candidates:
                content_embedding = self.embedding_service.get_embeddings(
                    candidate['content']
                )
                similarity = self.embedding_service.compute_similarity(
                    query_embedding,
                    content_embedding
                )
                candidate['rerank_score'] = similarity
            
            # 按重排序分数排序
            candidates.sort(
                key=lambda x: x['rerank_score'],
                reverse=True
            )
            
            # 返回top-k
            logger.info(f'✅ Reranked documents, returning top {rerank_top_k}')
            return candidates[:rerank_top_k]
        except Exception as e:
            logger.error(f'❌ Failed to retrieve with rerank: {str(e)}')
            return []
    
    def build_context(
        self,
        retrieved_docs: List[Dict[str, Any]],
        max_context_length: int = 4000
    ) -> str:
        """
        构建上下文
        
        Args:
            retrieved_docs: 检索到的文档列表
            max_context_length: 最大上下文长度
            
        Returns:
            构建的上下文字符串
        """
        try:
            context_parts = []
            current_length = 0
            
            for doc in retrieved_docs:
                content = doc['content']
                metadata = doc.get('metadata', {})
                
                # 格式化文档片段
                source = metadata.get('source', '未知来源')
                page = metadata.get('page', 'N/A')
                
                doc_text = f"[来源: {source}, 页码: {page}]\n{content}\n"
                
                # 检查长度限制
                if current_length + len(doc_text) > max_context_length:
                    # 截断最后一个文档
                    remaining_space = max_context_length - current_length
                    if remaining_space > 100:  # 至少保留100字符
                        truncated_content = content[:remaining_space - 50]
                        doc_text = f"[来源: {source}, 页码: {page}]\n{truncated_content}...\n"
                        context_parts.append(doc_text)
                    break
                
                context_parts.append(doc_text)
                current_length += len(doc_text)
            
            context = '\n'.join(context_parts)
            logger.info(f'✅ Built context with {len(context_parts)} documents')
            return context
        except Exception as e:
            logger.error(f'❌ Failed to build context: {str(e)}')
            return ''
    
    def generate_prompt(
        self,
        query: str,
        context: str,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        生成LLM提示词
        
        Args:
            query: 用户查询
            context: 检索到的上下文
            conversation_history: 对话历史
            
        Returns:
            完整的提示词
        """
        prompt_parts = [
            '你是一个专业的智能客服助手，基于提供的知识库信息回答用户问题。',
            '',
            '【知识库信息】',
            context,
            '',
            '【回答要求】',
            '1. 优先使用知识库中的信息回答问题',
            '2. 如果知识库中没有相关信息，明确告知用户',
            '3. 回答要准确、简洁、友好',
            '4. 可以引用知识库中的具体内容',
            '5. 保持专业和礼貌的语气',
            ''
        ]
        
        # 添加对话历史
        if conversation_history and len(conversation_history) > 0:
            prompt_parts.append('【对话历史】')
            for msg in conversation_history[-3:]:  # 只使用最近3轮对话
                role = '用户' if msg['role'] == 'user' else '助手'
                prompt_parts.append(f'{role}: {msg["content"]}')
            prompt_parts.append('')
        
        prompt_parts.extend([
            '【当前问题】',
            query,
            '',
            '【回答】'
        ])
        
        return '\n'.join(prompt_parts)
    
    def hybrid_search(
        self,
        query: str,
        top_k: int = 5,
        keyword_weight: float = 0.3,
        vector_weight: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        混合搜索（关键词+向量）
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            keyword_weight: 关键词搜索权重
            vector_weight: 向量搜索权重
            
        Returns:
            混合搜索结果
        """
        try:
            # 向量搜索
            vector_results = self.retrieve(query, top_k=top_k * 2)
            
            # 关键词搜索（简单的文本匹配）
            query_lower = query.lower()
            query_terms = query_lower.split()
            
            for result in vector_results:
                content_lower = result['content'].lower()
                
                # 计算关键词匹配分数
                keyword_score = 0
                for term in query_terms:
                    if term in content_lower:
                        keyword_score += 1
                keyword_score = min(keyword_score / len(query_terms), 1.0)
                
                result['keyword_score'] = keyword_score
                
                # 计算混合分数
                result['hybrid_score'] = (
                    keyword_weight * keyword_score +
                    vector_weight * result.get('similarity_score', 0)
                )
            
            # 按混合分数排序
            vector_results.sort(
                key=lambda x: x['hybrid_score'],
                reverse=True
            )
            
            logger.info(f'✅ Hybrid search completed')
            return vector_results[:top_k]
        except Exception as e:
            logger.error(f'❌ Failed to perform hybrid search: {str(e)}')
            return self.retrieve(query, top_k=top_k)
    
    def answer_question(
        self,
        query: str,
        use_hybrid_search: bool = True,
        use_rerank: bool = True,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        回答问题（完整的RAG流程）
        
        Args:
            query: 用户问题
            use_hybrid_search: 是否使用混合搜索
            use_rerank: 是否使用重排序
            conversation_history: 对话历史
            
        Returns:
            包含答案和元数据的字典
        """
        try:
            logger.info(f'Processing query: {query}')
            
            # 检索相关文档
            if use_rerank:
                retrieved_docs = self.retrieve_with_rerank(query)
            elif use_hybrid_search:
                retrieved_docs = self.hybrid_search(query)
            else:
                retrieved_docs = self.retrieve(query)
            
            if not retrieved_docs:
                return {
                    'answer': '抱歉，我在知识库中没有找到相关信息。您可以换个方式提问，或者联系人工客服。',
                    'sources': [],
                    'confidence': 0.0,
                    'query': query
                }
            
            # 构建上下文
            context = self.build_context(retrieved_docs)
            
            # 生成提示词
            prompt = self.generate_prompt(query, context, conversation_history)
            
            # 提取来源信息
            sources = []
            for doc in retrieved_docs[:3]:  # 最多返回3个来源
                metadata = doc.get('metadata', {})
                sources.append({
                    'content': doc['content'][:200] + '...',
                    'source': metadata.get('source', '未知'),
                    'page': metadata.get('page', 'N/A'),
                    'score': doc.get('similarity_score', 0.0)
                })
            
            # 计算置信度
            confidence = retrieved_docs[0].get('similarity_score', 0.0)
            
            logger.info(f'✅ Generated answer with confidence: {confidence:.2f}')
            
            return {
                'answer': prompt,  # 在实际使用中，这里应该是LLM生成的答案
                'sources': sources,
                'confidence': confidence,
                'query': query,
                'context': context,
                'retrieved_count': len(retrieved_docs)
            }
        except Exception as e:
            logger.error(f'❌ Failed to answer question: {str(e)}')
            return {
                'answer': '抱歉，处理您的问题时出现了错误。请稍后再试。',
                'sources': [],
                'confidence': 0.0,
                'query': query,
                'error': str(e)
            }

# 创建全局单例
_rag_service = None

def get_rag_service() -> RAGService:
    """获取RAG服务单例"""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service