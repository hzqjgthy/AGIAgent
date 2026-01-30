"""
RAG查询服务 - 检索增强生成
"""

from typing import List, Dict, Any, Optional
from loguru import logger
import json

from app.services.rag.vector_store import vector_store_service
from app.services.rag.document_processor import document_processor
from app.services.llm.llm_service import llm_service
from app.services.graph_rag.neo4j_service import neo4j_service
from app.core.config import settings


class RAGService:
    """RAG服务"""
    
    def __init__(self):
        self.vector_store = vector_store_service
        self.llm_service = llm_service
        self.neo4j_service = neo4j_service
        self.top_k = settings.TOP_K_RESULTS
    
    async def query(
        self,
        question: str,
        use_rag: bool = True,
        use_graph_rag: bool = True,
        top_k: Optional[int] = None,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        RAG查询主入口
        
        Args:
            question: 用户问题
            use_rag: 是否使用向量检索
            use_graph_rag: 是否使用图检索
            top_k: 检索的文档数量
            filters: 元数据过滤条件
        
        Returns:
            包含答案、来源、图信息的字典
        """
        try:
            top_k = top_k or self.top_k
            
            # 1. 向量检索
            rag_context = ''
            sources = []
            if use_rag:
                rag_result = await self._vector_retrieve(question, top_k, filters)
                rag_context = rag_result['context']
                sources = rag_result['sources']
            
            # 2. 图检索
            graph_context = ''
            graph_info = None
            if use_graph_rag:
                graph_result = await self._graph_retrieve(question)
                graph_context = graph_result['context']
                graph_info = graph_result['info']
            
            # 3. 组合上下文
            combined_context = self._combine_contexts(rag_context, graph_context)
            
            # 4. 生成答案
            answer = await self.llm_service.generate_answer(
                question=question,
                context=combined_context,
                use_rag=use_rag,
                use_graph_rag=use_graph_rag
            )
            
            result = {
                'answer': answer,
                'sources': sources,
                'graph_info': graph_info,
                'context_used': combined_context,
                'rag_used': use_rag,
                'graph_rag_used': use_graph_rag
            }
            
            logger.info(f'✅ RAG查询完成，答案长度: {len(answer)}')
            return result
            
        except Exception as e:
            logger.error(f'❌ RAG查询失败: {str(e)}')
            raise
    
    async def _vector_retrieve(
        self,
        query: str,
        top_k: int,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """向量检索"""
        try:
            # 生成查询向量
            query_embedding = await self.llm_service.generate_embedding(query)
            
            # 搜索相似文档
            search_results = await self.vector_store.search(
                query_embedding=query_embedding,
                n_results=top_k,
                where=filters
            )
            
            # 提取上下文和来源
            context_parts = []
            sources = []
            
            if search_results['documents'] and search_results['documents'][0]:
                for i, doc in enumerate(search_results['documents'][0]):
                    metadata = search_results['metadatas'][0][i] if search_results['metadatas'] else {}
                    distance = search_results['distances'][0][i] if search_results['distances'] else 0
                    
                    context_parts.append(f'[来源{i+1}] {doc}')
                    
                    sources.append({
                        'content': doc[:200] + '...' if len(doc) > 200 else doc,
                        'metadata': metadata,
                        'score': 1 - distance,  # 转换为相似度分数
                        'type': 'vector'
                    })
            
            context = '\n\n'.join(context_parts)
            
            logger.info(f'✅ 向量检索完成，找到 {len(sources)} 个相关文档')
            return {'context': context, 'sources': sources}
            
        except Exception as e:
            logger.error(f'❌ 向量检索失败: {str(e)}')
            return {'context': '', 'sources': []}
    
    async def _graph_retrieve(self, query: str) -> Dict[str, Any]:
        """图检索"""
        try:
            # 从问题中提取实体
            entities = await self.neo4j_service.extract_entities(query)
            
            # 在图中检索相关实体和关系
            graph_data = await self.neo4j_service.search_related_context(
                entities,
                max_hops=settings.GRAPH_MAX_HOPS
            )
            
            # 构建图上下文
            context = self._format_graph_context(graph_data)
            
            graph_info = {
                'entities': entities,
                'graph_data': graph_data,
                'node_count': len(graph_data.get('nodes', [])),
                'relationship_count': len(graph_data.get('relationships', []))
            }
            
            logger.info(f'✅ 图检索完成，找到 {len(entities)} 个实体')
            return {'context': context, 'info': graph_info}
            
        except Exception as e:
            logger.error(f'❌ 图检索失败: {str(e)}')
            return {'context': '', 'info': None}
    
    def _combine_contexts(self, rag_context: str, graph_context: str) -> str:
        """组合RAG和GraphRAG上下文"""
        contexts = []
        
        if rag_context:
            contexts.append(f'=== 文档知识库 ===\n{rag_context}')
        
        if graph_context:
            contexts.append(f'=== 知识图谱 ===\n{graph_context}')
        
        return '\n\n'.join(contexts) if contexts else ''
    
    def _format_graph_context(self, graph_data: Dict[str, Any]) -> str:
        """格式化图上下文为文本"""
        try:
            parts = []
            
            nodes = graph_data.get('nodes', [])
            relationships = graph_data.get('relationships', [])
            
            if nodes:
                parts.append('相关实体:')
                for node in nodes[:10]:  # 限制数量
                    parts.append(f'- {node.get(\"name\", \"未知\")} ({node.get(\"type\", \"未知\")})')
            
            if relationships:
                parts.append('\\n关系:')
                for rel in relationships[:10]:
                    source = rel.get('source', '未知')
                    target = rel.get('target', '未知')
                    rel_type = rel.get('type', '未知')
                    parts.append(f'- {source} -[{rel_type}]-> {target}')
            
            return '\\n'.join(parts)
            
        except Exception as e:
            logger.error(f'❌ 格式化图上下文失败: {str(e)}')
            return ''
    
    async def add_document_to_rag(
        self,
        file_path: str,
        document_id: int,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """将文档添加到RAG系统"""
        try:
            # 处理文档
            chunks = await document_processor.process_document(file_path, document_id)
            
            # 生成向量
            texts = [chunk['content'] for chunk in chunks]
            embeddings = await self.llm_service.generate_embeddings(texts)
            
            # 准备元数据
            metadatas = [chunk['metadata'] for chunk in chunks]
            ids = [chunk['id'] for chunk in chunks]
            
            # 添加到向量库
            await self.vector_store.add_documents(
                documents=texts,
                metadatas=metadatas,
                ids=ids,
                embeddings=embeddings
            )
            
            logger.info(f'✅ 文档已添加到RAG系统: {len(chunks)} 个分块')
            return True
            
        except Exception as e:
            logger.error(f'❌ 添加文档到RAG失败: {str(e)}')
            return False
    
    async def rerank_results(
        self,
        query: str,
        results: List[Dict[str, Any]],
        top_n: int = 3
    ) -> List[Dict[str, Any]]:
        """重新排序检索结果"""
        try:
            # 使用LLM进行重排序
            reranked = await self.llm_service.rerank(query, results, top_n)
            return reranked
        except Exception as e:
            logger.error(f'❌ 重排序失败: {str(e)}')
            return results[:top_n]


# 单例实例
rag_service = RAGService()