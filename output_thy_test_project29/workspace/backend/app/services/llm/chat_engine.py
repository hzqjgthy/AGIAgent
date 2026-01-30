from typing import List, Dict, Any, Optional, AsyncGenerator
from openai import AsyncOpenAI
from app.core.config import settings
from app.services.rag.retriever import RAGEngine
from app.services.graphrag.graph_builder import GraphRAGRetriever
from loguru import logger
import json

class ChatEngine:
    """聊天引擎 - 结合RAG和LLM生成智能回复"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.rag_engine = RAGEngine()
        self.graph_retriever = GraphRAGRetriever()
        self.model = settings.OPENAI_MODEL
        
        # 系统提示词
        self.system_prompt = '''你是一个专业的智能客服助手。你的职责是：
1. 基于提供的知识库内容回答用户问题
2. 如果知识库中没有相关信息，诚实告知用户
3. 回答要准确、清晰、友好
4. 可以引用知识库中的具体内容
5. 使用知识图谱中的实体关系来增强回答的准确性

回答时请：
- 先直接回答问题
- 如果有引用，标注来源
- 保持简洁但完整
- 使用友好的语气'''
    
    async def chat(
        self,
        query: str,
        conversation_history: List[Dict] = None,
        use_rag: bool = True,
        use_graph: bool = True
    ) -> AsyncGenerator[str, None]:
        """流式聊天回复"""
        
        # 构建上下文
        context = await self._build_context(query, use_rag, use_graph)
        
        # 构建消息历史
        messages = [
            {'role': 'system', 'content': self.system_prompt}
        ]
        
        # 添加上下文
        if context:
            messages.append({
                'role': 'system',
                'content': f'以下是从知识库中检索到的相关信息：\n\n{context}'
            })
        
        # 添加历史对话
        if conversation_history:
            messages.extend(conversation_history[-5:])  # 只保留最近5轮对话
        
        # 添加当前查询
        messages.append({'role': 'user', 'content': query})
        
        # 流式生成回复
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
                temperature=0.7,
                max_tokens=1000
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    
        except Exception as e:
            logger.error(f'LLM生成错误: {str(e)}')
            yield '抱歉，我遇到了一些问题，请稍后再试。'
    
    async def _build_context(
        self,
        query: str,
        use_rag: bool = True,
        use_graph: bool = True
    ) -> str:
        """构建RAG和GraphRAG上下文"""
        context_parts = []
        
        # RAG检索
        if use_rag:
            try:
                rag_context = self.rag_engine.generate_context(query, top_k=3)
                context_parts.append('【向量检索结果】')
                context_parts.append(rag_context)
            except Exception as e:
                logger.error(f'RAG检索错误: {str(e)}')
        
        # GraphRAG检索
        if use_graph:
            try:
                graph_results = self.graph_retriever.retrieve(query, top_k=3)
                if graph_results:
                    graph_context = self._format_graph_context(graph_results)
                    context_parts.append('\n【知识图谱检索结果】')
                    context_parts.append(graph_context)
            except Exception as e:
                logger.error(f'GraphRAG检索错误: {str(e)}')
        
        return '\n\n'.join(context_parts)
    
    def _format_graph_context(self, graph_results: List[Dict]) -> str:
        """格式化图谱上下文"""
        formatted = []
        
        for result in graph_results:
            metadata = result.get('metadata', {})
            entities = metadata.get('entities', [])
            graph_info = metadata.get('graph_context', '')
            
            item = f'内容: {result["content"]}\n'
            
            if entities:
                item += f'相关实体: {", ".join(entities)}\n'
            
            if graph_info:
                item += f'实体关系: {graph_info}\n'
            
            formatted.append(item)
        
        return '\n'.join(formatted)
    
    async def get_answer(
        self,
        query: str,
        conversation_history: List[Dict] = None,
        use_rag: bool = True,
        use_graph: bool = True
    ) -> Dict[str, Any]:
        """获取完整回答（非流式）"""
        response_parts = []
        
        async for chunk in self.chat(query, conversation_history, use_rag, use_graph):
            response_parts.append(chunk)
        
        full_response = ''.join(response_parts)
        
        return {
            'answer': full_response,
            'query': query,
            'sources': self._extract_sources(conversation_history)
        }
    
    def _extract_sources(self, conversation_history: List[Dict]) -> List[Dict]:
        """提取信息源"""
        # 简化实现，实际应该从RAG结果中提取
        return []
    
    def close(self):
        """关闭连接"""
        self.graph_retriever.close()

class DocumentProcessor:
    """文档处理器 - 处理文档上传和索引"""
    
    def __init__(self):
        self.rag_engine = RAGEngine()
        self.graph_builder = None  # 延迟初始化
        from app.services.graphrag.graph_builder import KnowledgeGraphBuilder
        self.graph_builder = KnowledgeGraphBuilder()
    
    def process_document(
        self,
        text: str,
        filename: str,
        metadata: Dict = None,
        build_graph: bool = True
    ) -> Dict[str, Any]:
        """处理文档：分块、向量化、构建图谱"""
        result = {
            'filename': filename,
            'status': 'success',
            'chunks_created': 0,
            'entities_extracted': 0,
            'relations_extracted': 0
        }
        
        try:
            # 1. RAG索引
            metadata_with_file = {
                **(metadata or {}),
                'filename': filename,
                'source': 'uploaded_document'
            }
            
            chunk_ids = self.rag_engine.index_document(text, metadata_with_file)
            result['chunks_created'] = len(chunk_ids)
            
            # 2. 构建知识图谱
            if build_graph:
                doc_id = f'doc_{filename}_{hash(text)}'
                entities, relations = self.graph_builder.extract_entities_and_relations(text)
                
                self.graph_builder.add_document_graph(doc_id, text, metadata_with_file)
                result['entities_extracted'] = len(entities)
                result['relations_extracted'] = len(relations)
            
            logger.info(f'文档 {filename} 处理完成')
            
        except Exception as e:
            logger.error(f'文档处理错误: {str(e)}')
            result['status'] = 'error'
            result['error'] = str(e)
        
        return result
    
    def delete_document(self, doc_id: str):
        """删除文档及其索引"""
        # 从向量数据库删除
        self.rag_engine.vector_retriever.delete_documents([doc_id])
        
        # 从知识图谱删除（需要实现）
        logger.info(f'文档 {doc_id} 已删除')
    
    def close(self):
        """关闭连接"""
        if self.graph_builder:
            self.graph_builder.close()

class AnalyticsService:
    """分析服务 - 收集和分析使用数据"""
    
    def __init__(self):
        self.metrics = {
            'total_queries': 0,
            'successful_queries': 0,
            'failed_queries': 0,
            'avg_response_time': 0.0,
            'rag_usage_count': 0,
            'graph_usage_count': 0
        }
    
    def log_query(self, query: str, success: bool, response_time: float, use_rag: bool, use_graph: bool):
        """记录查询指标"""
        self.metrics['total_queries'] += 1
        
        if success:
            self.metrics['successful_queries'] += 1
        else:
            self.metrics['failed_queries'] += 1
        
        # 更新平均响应时间
        current_avg = self.metrics['avg_response_time']
        total = self.metrics['total_queries']
        self.metrics['avg_response_time'] = (current_avg * (total - 1) + response_time) / total
        
        if use_rag:
            self.metrics['rag_usage_count'] += 1
        
        if use_graph:
            self.metrics['graph_usage_count'] += 1
        
        logger.info(f'查询指标已更新: {query[:50]}...')
    
    def get_metrics(self) -> Dict[str, Any]:
        """获取分析指标"""
        return self.metrics.copy()
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        metrics = self.get_metrics()
        total = metrics['total_queries']
        
        return {
            'total_queries': total,
            'success_rate': metrics['successful_queries'] / total if total > 0 else 0,
            'failure_rate': metrics['failed_queries'] / total if total > 0 else 0,
            'avg_response_time': metrics['avg_response_time'],
            'rag_usage_rate': metrics['rag_usage_count'] / total if total > 0 else 0,
            'graph_usage_rate': metrics['graph_usage_count'] / total if total > 0 else 0,
        }