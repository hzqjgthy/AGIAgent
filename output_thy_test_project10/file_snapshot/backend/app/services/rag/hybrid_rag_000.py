from typing import List, Dict, Optional
from loguru import logger
from app.services.rag.vector_rag import vector_rag_service
from app.services.graphrag.graph_rag import graph_rag_service
from openai import OpenAI
from app.core.config import settings

class HybridRAGService:
    """混合RAG服务 - 结合向量搜索和知识图谱"""
    
    def __init__(self):
        self.client = None
        if settings.OPENAI_API_KEY:
            self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
    
    def search(self, query: str, top_k: int = 5, rag_type: str = 'hybrid') -> Dict:
        """
        混合搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            rag_type: 搜索类型 ('vector', 'graph', 'hybrid')
            
        Returns:
            搜索结果字典，包含来源、内容、分数等
        """
        results = {
            'query': query,
            'rag_type': rag_type,
            'sources': [],
            'combined_context': ''
        }
        
        try:
            if rag_type == 'vector':
                # 仅向量搜索
                vector_results = vector_rag_service.search(query, top_k)
                results['sources'] = self._format_vector_results(vector_results)
                
            elif rag_type == 'graph':
                # 仅知识图谱搜索
                graph_results = graph_rag_service.search(query, top_k)
                results['sources'] = self._format_graph_results(graph_results)
                
            else:  # hybrid
                # 混合搜索：结合向量和图谱
                vector_results = vector_rag_service.search(query, top_k // 2 + 1)
                graph_results = graph_rag_service.search(query, top_k // 2 + 1)
                
                # 合并和重排序
                combined = self._merge_and_rerank(vector_results, graph_results, top_k)
                results['sources'] = combined
            
            # 构建上下文
            results['combined_context'] = self._build_context(results['sources'])
            
            logger.info(f'混合搜索完成，类型: {rag_type}，返回 {len(results["sources"])} 个结果')
            return results
            
        except Exception as e:
            logger.error(f'混合搜索失败: {str(e)}')
            return results
    
    def _format_vector_results(self, results: List[Dict]) -> List[Dict]:
        """格式化向量搜索结果"""
        formatted = []
        for result in results:
            formatted.append({
                'content': result['content'],
                'score': result['score'],
                'source_type': 'vector',
                'metadata': result.get('metadata', {}),
                'doc_id': result.get('doc_id', '')
            })
        return formatted
    
    def _format_graph_results(self, results: List[Dict]) -> List[Dict]:
        """格式化知识图谱搜索结果"""
        formatted = []
        for result in results:
            formatted.append({
                'content': result['content'],
                'score': result['score'],
                'source_type': 'graph',
                'doc_id': result.get('doc_id', ''),
                'entity_name': result.get('entity_name', ''),
                'entity_type': result.get('entity_type', ''),
                'search_type': result.get('search_type', '')
            })
        return formatted
    
    def _merge_and_rerank(self, vector_results: List[Dict], graph_results: List[Dict], top_k: int) -> List[Dict]:
        """
        合并向量和图谱结果，并重新排序
        
        Args:
            vector_results: 向量搜索结果
            graph_results: 图谱搜索结果
            top_k: 返回结果数量
            
        Returns:
            合并并排序后的结果
        """
        # 格式化结果
        formatted_vector = self._format_vector_results(vector_results)
        formatted_graph = self._format_graph_results(graph_results)
        
        # 合并结果
        combined = formatted_vector + formatted_graph
        
        # 去重（基于内容相似度）
        unique_results = []
        seen_contents = set()
        
        for result in combined:
            # 简单去重：检查内容是否已经存在
            content_key = result['content'][:100]  # 使用前100个字符作为key
            if content_key not in seen_contents:
                seen_contents.add(content_key)
                unique_results.append(result)
        
        # 根据分数排序
        unique_results.sort(key=lambda x: x['score'], reverse=True)
        
        # 如果有图谱结果，给予额外权重
        for result in unique_results:
            if result['source_type'] == 'graph':
                result['score'] = min(result['score'] * 1.2, 1.0)  # 提升20%分数
        
        # 重新排序
        unique_results.sort(key=lambda x: x['score'], reverse=True)
        
        return unique_results[:top_k]
    
    def _build_context(self, sources: List[Dict]) -> str:
        """
        构建上下文字符串
        
        Args:
            sources: 搜索结果列表
            
        Returns:
            构建的上下文字符串
        """
        if not sources:
            return ''
        
        context_parts = []
        for idx, source in enumerate(sources, 1):
            source_type = source.get('source_type', 'unknown')
            content = source['content']
            score = source['score']
            
            context_part = f'[来源 {idx} - {source_type} 相关度: {score:.2f}]\n{content}'
            context_parts.append(context_part)
        
        return '\n\n'.join(context_parts)
    
    def generate_response(self, query: str, search_results: Dict, conversation_history: List[Dict] = None) -> str:
        """
        基于搜索结果生成回答
        
        Args:
            query: 用户查询
            search_results: 搜索结果
            conversation_history: 对话历史
            
        Returns:
            生成的回答
        """
        try:
            if not self.client:
                return self._generate_simple_response(query, search_results)
            
            # 构建提示词
            context = search_results.get('combined_context', '')
            
            system_prompt = f'''你是一个专业的客服助手。请根据以下知识库内容回答用户问题。

知识库内容：
{context}

回答要求：
1. 优先使用知识库中的信息回答
2. 如果知识库中没有相关信息，诚实告知用户
3. 回答要准确、专业、友好
4. 可以适当引用知识库来源
5. 用中文回答'''
            
            # 构建消息列表
            messages = [{'role': 'system', 'content': system_prompt}]
            
            # 添加对话历史
            if conversation_history:
                for hist_msg in conversation_history[-5:]:  # 只使用最近5轮对话
                    messages.append({
                        'role': hist_msg['role'],
                        'content': hist_msg['content']
                    })
            
            # 添加当前查询
            messages.append({'role': 'user', 'content': query})
            
            # 调用OpenAI API
            response = self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=messages,
                temperature=settings.TEMPERATURE,
                max_tokens=1000
            )
            
            answer = response.choices[0].message.content.strip()
            
            logger.info('成功生成AI回答')
            return answer
            
        except Exception as e:
            logger.error(f'生成AI回答失败: {str(e)}')
            return self._generate_simple_response(query, search_results)
    
    def _generate_simple_response(self, query: str, search_results: Dict) -> str:
        """
        生成简单回答（不使用LLM）
        
        Args:
            query: 用户查询
            search_results: 搜索结果
            
        Returns:
            简单回答
        """
        sources = search_results.get('sources', [])
        
        if not sources:
            return '抱歉，我没有找到相关信息。您可以尝试换个问法或者联系人工客服。'
        
        # 返回最相关的结果
        top_result = sources[0]
        content = top_result['content']
        source_type = top_result.get('source_type', '知识库')
        score = top_result['score']
        
        response = f'根据{source_type}搜索结果（相关度：{score:.0%}），为您找到以下信息：\n\n{content}'
        
        if len(sources) > 1:
            response += f'\n\n还有{len(sources)-1}条相关信息，如需了解更多请告诉我。'
        
        return response
    
    def get_confidence_score(self, search_results: Dict) -> int:
        """
        计算置信度分数
        
        Args:
            search_results: 搜索结果
            
        Returns:
            置信度分数（0-100）
        """
        sources = search_results.get('sources', [])
        
        if not sources:
            return 0
        
        # 基于最高相关度分数计算置信度
        max_score = max([s['score'] for s in sources])
        
        # 转换为0-100的分数
        confidence = int(max_score * 100)
        
        # 如果有多个高分结果，提高置信度
        high_score_count = sum(1 for s in sources if s['score'] > 0.8)
        if high_score_count >= 2:
            confidence = min(confidence + 10, 100)
        
        return confidence
    
    def explain_search(self, query: str, search_results: Dict) -> str:
        """
        解释搜索过程
        
        Args:
            query: 查询文本
            search_results: 搜索结果
            
        Returns:
            搜索过程解释
        """
        rag_type = search_results.get('rag_type', 'hybrid')
        sources = search_results.get('sources', [])
        
        explanation = f'查询：{query}\n'
        explanation += f'搜索模式：{rag_type}\n'
        explanation += f'找到 {len(sources)} 条相关信息\n\n'
        
        for idx, source in enumerate(sources, 1):
            source_type = source.get('source_type', 'unknown')
            score = source['score']
            content_preview = source['content'][:100] + '...' if len(source['content']) > 100 else source['content']
            
            explanation += f'{idx}. [{source_type}] 相关度: {score:.2%}\n'
            explanation += f'   内容：{content_preview}\n\n'
        
        return explanation

# 创建全局实例
hybrid_rag_service = HybridRAGService()