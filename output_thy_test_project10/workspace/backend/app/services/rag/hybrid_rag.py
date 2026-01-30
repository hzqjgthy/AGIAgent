"""
混合检索增强生成服务
结合向量检索和图检索的优势
"""
from typing import List, Dict, Any, Optional
from loguru import logger
import asyncio

from app.services.rag.vector_rag import vector_rag_service
from app.services.graphrag.graph_rag import graph_rag_service
from app.core.config import settings


class HybridRAGService:
    """混合RAG服务"""
    
    def __init__(self):
        """初始化混合RAG服务"""
        self.vector_service = vector_rag_service
        self.graph_service = graph_rag_service
    
    async def search_and_generate(
        self,
        query: str,
        use_rag: bool = True,
        rag_type: str = "hybrid",
        conversation_history: Optional[List[Dict[str, str]]] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        执行检索并生成答案
        
        Args:
            query: 用户查询
            use_rag: 是否使用RAG
            rag_type: RAG类型 ('hybrid', 'vector', 'graph')
            conversation_history: 对话历史
            top_k: 检索结果数量
        
        Returns:
            包含答案、来源、置信度的字典
        """
        try:
            sources = []
            confidence_score = 0.0
            
            if use_rag:
                # 根据RAG类型执行不同的检索策略
                if rag_type == "vector":
                    # 仅向量检索
                    vector_results = await self.vector_service.search(
                        query=query,
                        top_k=top_k,
                        score_threshold=0.5
                    )
                    sources = vector_results
                    confidence_score = self._calculate_confidence(vector_results, query)
                
                elif rag_type == "graph":
                    # 仅图检索
                    graph_results = await self.graph_service.search(
                        query=query,
                        top_k=top_k
                    )
                    sources = graph_results
                    confidence_score = self._calculate_confidence(graph_results, query)
                
                else:  # hybrid
                    # 混合检索：并行执行向量检索和图检索
                    vector_task = self.vector_service.search(
                        query=query,
                        top_k=top_k // 2,
                        score_threshold=0.5
                    )
                    graph_task = self.graph_service.search(
                        query=query,
                        top_k=top_k // 2
                    )
                    
                    vector_results, graph_results = await asyncio.gather(
                        vector_task, graph_task
                    )
                    
                    # 合并和重排序结果
                    sources = self._merge_and_rerank(
                        vector_results,
                        graph_results,
                        query,
                        top_k
                    )
                    confidence_score = self._calculate_confidence(sources, query)
            
            # 基于检索结果生成答案
            answer = await self._generate_answer(
                query=query,
                sources=sources,
                conversation_history=conversation_history or [],
                use_rag=use_rag
            )
            
            return {
                "answer": answer,
                "sources": [
                    {
                        "content": s["content"],
                        "metadata": s.get("metadata", {}),
                        "score": s.get("score", 0.0)
                    }
                    for s in sources
                ],
                "confidence_score": confidence_score,
                "rag_type": rag_type if use_rag else None
            }
            
        except Exception as e:
            logger.error(f"混合RAG处理失败: {e}")
            # 返回降级答案
            return {
                "answer": await self._generate_fallback_answer(query),
                "sources": [],
                "confidence_score": 0.0,
                "rag_type": None
            }
    
    def _merge_and_rerank(
        self,
        vector_results: List[Dict[str, Any]],
        graph_results: List[Dict[str, Any]],
        query: str,
        top_k: int
    ) -> List[Dict[str, Any]]:
        """
        合并向量检索和图检索结果并重排序
        
        Args:
            vector_results: 向量检索结果
            graph_results: 图检索结果
            query: 原始查询
            top_k: 最终返回数量
        
        Returns:
            重排序后的结果列表
        """
        # 合并结果
        all_results = []
        
        # 向量结果权重稍高（因为语义相似度通常更准确）
        for result in vector_results:
            result["weighted_score"] = result.get("score", 0.0) * 0.6
            all_results.append(result)
        
        for result in graph_results:
            result["weighted_score"] = result.get("score", 0.0) * 0.4
            all_results.append(result)
        
        # 去重（基于内容相似性）
        unique_results = []
        seen_contents = set()
        
        for result in all_results:
            # 简单的内容去重（实际应使用更复杂的相似度计算）
            content_key = result["content"][:100]
            if content_key not in seen_contents:
                seen_contents.add(content_key)
                unique_results.append(result)
        
        # 按加权分数排序
        unique_results.sort(
            key=lambda x: x["weighted_score"],
            reverse=True
        )
        
        return unique_results[:top_k]
    
    def _calculate_confidence(
        self,
        sources: List[Dict[str, Any]],
        query: str
    ) -> float:
        """
        计算答案的置信度
        
        Args:
            sources: 检索到的来源
            query: 原始查询
        
        Returns:
            置信度分数 (0-1)
        """
        if not sources:
            return 0.0
        
        # 基于检索分数计算置信度
        scores = [s.get("score", 0.0) for s in sources]
        
        if not scores:
            return 0.0
        
        # 使用最高分数和平均分数的加权组合
        max_score = max(scores)
        avg_score = sum(scores) / len(scores)
        
        confidence = max_score * 0.7 + avg_score * 0.3
        
        # 确保在0-1范围内
        return max(0.0, min(1.0, confidence))
    
    async def _generate_answer(
        self,
        query: str,
        sources: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]],
        use_rag: bool
    ) -> str:
        """
        生成答案
        
        Args:
            query: 用户查询
            sources: 检索到的来源
            conversation_history: 对话历史
            use_rag: 是否使用了RAG
        
        Returns:
            生成的答案文本
        """
        try:
            if use_rag and sources:
                # 基于RAG的答案生成
                context = self._build_context(sources)
                
                prompt = f"""基于以下上下文信息回答用户问题。

上下文信息：
{context}

用户问题：{query}

对话历史：
{self._format_history(conversation_history)}

请提供准确、有用的回答。如果上下文信息不足以回答问题，请明确说明。
"""
                
                # 这里应该调用OpenAI的GPT API
                # 为演示，使用模板生成
                answer = self._template_answer(query, sources)
                
            else:
                # 不使用RAG的普通对话
                prompt = f"""用户问题：{query}

对话历史：
{self._format_history(conversation_history)}

请提供有帮助的回答。
"""
                
                # 通用回答模板
                answer = self._general_answer(query)
            
            return answer
            
        except Exception as e:
            logger.error(f"生成答案失败: {e}")
            return "抱歉，我遇到了一些问题，请稍后再试。"
    
    def _build_context(self, sources: List[Dict[str, Any]]) -> str:
        """构建上下文字符串"""
        context_parts = []
        for idx, source in enumerate(sources, 1):
            content = source.get("content", "")
            score = source.get("score", 0.0)
            context_parts.append(
                f"[来源{idx}] (相关度: {score:.2f})\n{content}\n"
            )
        return "\n".join(context_parts)
    
    def _format_history(self, history: List[Dict[str, str]]) -> str:
        """格式化对话历史"""
        if not history:
            return "（无历史对话）"
        
        formatted = []
        for msg in history[-5:]:  # 只使用最近5条
            role = "用户" if msg["role"] == "user" else "助手"
            formatted.append(f"{role}: {msg['content']}")
        
        return "\n".join(formatted)
    
    def _template_answer(
        self,
        query: str,
        sources: List[Dict[str, Any]]
    ) -> str:
        """
        基于模板生成答案（演示用）
        
        实际应该调用GPT API
        """
        if not sources:
            return f"关于您询问的“{query}”，我在知识库中暂时没有找到相关信息。您可以尝试换一种问法，或提供更多背景信息。"
        
        # 使用最相关的来源生成答案
        top_source = sources[0]
        content = top_source.get("content", "")
        score = top_source.get("score", 0.0)
        
        if score > 0.8:
            return f"根据我的知识库，关于“{query}”的解答如下：\n\n{content}\n\n以上信息来自我们的知识库，希望对您有帮助。"
        elif score > 0.6:
            return f"我找到了一些与“{query}”相关的信息：\n\n{content}\n\n请注意，这可能不是最完整的答案，如有需要请提供更多细节。"
        else:
            return f"我找到了一些可能与“{query}”相关的信息，但相关性不是很高：\n\n{content}\n\n建议您提供更多上下文信息，以便我给出更准确的答案。"
    
    def _general_answer(self, query: str) -> str:
        """
        生成通用回答（不使用RAG）
        
        实际应该调用GPT API
        """
        return f"感谢您的提问：“{query}”。\n\n这是一个很好的问题。不过，由于没有启用知识库检索，我目前只能提供通用的回答。\n\n如果您需要更专业和准确的回答，建议您启用RAG功能，这样我就能从我们的知识库中找到最相关的信息来帮助您。"
    
    async def _generate_fallback_answer(self, query: str) -> str:
        """生成降级答案"""
        return "抱歉，我目前无法处理您的请求。请稍后再试，或者联系我们的技术支持团队。"


# 全局单例
hybrid_rag_service = HybridRAGService()