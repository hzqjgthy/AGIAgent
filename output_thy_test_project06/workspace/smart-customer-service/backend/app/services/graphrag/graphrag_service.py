from typing import List, Dict, Any, Optional
from app.services.rag.rag_service import get_rag_service
from app.services.graphrag.graph_service import get_graph_service
from app.core.config import settings
from loguru import logger

class GraphRAGService:
    """GraphRAG服务（结合知识图谱的RAG）"""
    
    def __init__(self):
        self.rag_service = get_rag_service()
        self.graph_service = get_graph_service()
        self.enabled = settings.GRAPHRAG_ENABLED
    
    def enhance_with_graph(
        self,
        query: str,
        rag_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        使用知识图谱增强RAG结果
        
        Args:
            query: 用户查询
            rag_results: RAG检索结果
            
        Returns:
            增强后的结果
        """
        try:
            if not self.enabled or not rag_results:
                return rag_results
            
            # 从查询中提取实体
            query_entities = self.graph_service.extract_entities(query)
            
            if not query_entities:
                logger.info('No entities found in query, using pure RAG results')
                return rag_results
            
            logger.info(f'Found {len(query_entities)} entities in query')
            
            # 为每个RAG结果添加图谱上下文
            enhanced_results = []
            for result in rag_results:
                enhanced_result = result.copy()
                
                # 从检索到的内容中提取实体
                content_entities = self.graph_service.extract_entities(
                    result['content']
                )
                
                # 查找实体之间的关系
                entity_relations = []
                for query_entity in query_entities:
                    for content_entity in content_entities:
                        # 尝试查找两个实体之间的路径
                        path = self.graph_service.find_shortest_path(
                            query_entity['text'],
                            content_entity['text']
                        )
                        
                        if path:
                            entity_relations.append({
                                'query_entity': query_entity['text'],
                                'content_entity': content_entity['text'],
                                'path': path
                            })
                
                # 获取相关实体的详细上下文
                entity_contexts = []
                for entity in query_entities[:3]:  # 最多获取3个实体的上下文
                    context = self.graph_service.get_entity_context(
                        entity['text']
                    )
                    if context and context.get('related_entities'):
                        entity_contexts.append(context)
                
                enhanced_result['graph_entities'] = [
                    e['text'] for e in query_entities
                ]
                enhanced_result['entity_relations'] = entity_relations
                enhanced_result['entity_contexts'] = entity_contexts
                
                # 如果找到了图谱关系，提高该结果的权重
                if entity_relations or entity_contexts:
                    original_score = result.get('similarity_score', 0.5)
                    enhanced_result['similarity_score'] = min(
                        original_score * 1.2,  # 提高20%的权重
                        1.0
                    )
                    enhanced_result['graph_enhanced'] = True
                
                enhanced_results.append(enhanced_result)
            
            # 重新排序结果
            enhanced_results.sort(
                key=lambda x: x.get('similarity_score', 0),
                reverse=True
            )
            
            logger.info(f'✅ Enhanced {len(enhanced_results)} results with graph')
            return enhanced_results
        except Exception as e:
            logger.error(f'❌ Failed to enhance with graph: {str(e)}')
            return rag_results
    
    def retrieve_with_graph(
        self,
        query: str,
        top_k: int = 5,
        use_graph_search: bool = True
    ) -> List[Dict[str, Any]]:
        """
        结合图谱检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            use_graph_search: 是否使用图谱搜索
            
        Returns:
            检索结果
        """
        try:
            logger.info(f'Retrieving with graph for query: {query}')
            
            # 第一步：向量检索
            vector_results = self.rag_service.retrieve(query, top_k=top_k * 2)
            
            if not vector_results:
                return []
            
            # 第二步：图谱增强
            if use_graph_search:
                enhanced_results = self.enhance_with_graph(query, vector_results)
            else:
                enhanced_results = vector_results
            
            # 第三步：重排序并返回top-k
            enhanced_results.sort(
                key=lambda x: x.get('similarity_score', 0),
                reverse=True
            )
            
            logger.info(f'✅ GraphRAG retrieval returned {len(enhanced_results[:top_k])} results')
            return enhanced_results[:top_k]
        except Exception as e:
            logger.error(f'❌ Failed to retrieve with graph: {str(e)}')
            return self.rag_service.retrieve(query, top_k=top_k)
    
    def build_graph_enhanced_context(
        self,
        retrieved_docs: List[Dict[str, Any]],
        max_context_length: int = 5000
    ) -> str:
        """
        构建图谱增强的上下文
        
        Args:
            retrieved_docs: 检索到的文档
            max_context_length: 最大上下文长度
            
        Returns:
            增强的上下文字符串
        """
        try:
            context_parts = []
            current_length = 0
            
            # 添加文档内容
            for doc in retrieved_docs:
                content = doc['content']
                metadata = doc.get('metadata', {})
                
                source = metadata.get('source', '未知来源')
                page = metadata.get('page', 'N/A')
                
                doc_text = f"[来源: {source}, 页码: {page}]\n{content}\n"
                
                if current_length + len(doc_text) > max_context_length * 0.7:
                    break
                
                context_parts.append(doc_text)
                current_length += len(doc_text)
            
            # 添加图谱实体信息
            graph_entities = []
            for doc in retrieved_docs:
                if doc.get('graph_entities'):
                    graph_entities.extend(doc['graph_entities'])
            
            if graph_entities:
                unique_entities = list(set(graph_entities))
                entity_info = f"\n【相关实体】: {', '.join(unique_entities[:10])}\n"
                context_parts.append(entity_info)
            
            # 添加实体关系信息
            has_relations = any(doc.get('entity_relations') for doc in retrieved_docs)
            if has_relations:
                context_parts.append("\n【实体关系】:\n")
                for doc in retrieved_docs:
                    for relation in doc.get('entity_relations', [])[:3]:
                        if relation.get('path'):
                            path_nodes = relation['path']['nodes']
                            path_rels = relation['path']['relations']
                            relation_text = ' -> '.join([
                                f"{node['name']}({node['type']})" 
                                for node in path_nodes
                            ])
                            context_parts.append(f"- {relation_text}\n")
            
            context = '\n'.join(context_parts)
            logger.info(f'✅ Built graph-enhanced context')
            return context
        except Exception as e:
            logger.error(f'❌ Failed to build graph-enhanced context: {str(e)}')
            # 降级到普通上下文
            return self.rag_service.build_context(retrieved_docs, max_context_length)
    
    def answer_with_graph(
        self,
        query: str,
        use_hybrid_search: bool = True,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        使用GraphRAG回答问题
        
        Args:
            query: 用户问题
            use_hybrid_search: 是否使用混合搜索
            conversation_history: 对话历史
            
        Returns:
            包含答案和元数据的字典
        """
        try:
            logger.info(f'Processing query with GraphRAG: {query}')
            
            # 使用图谱增强检索
            retrieved_docs = self.retrieve_with_graph(query)
            
            if not retrieved_docs:
                return {
                    'answer': '抱歉，我在知识库和知识图谱中都没有找到相关信息。您可以换个方式提问，或者联系人工客服。',
                    'sources': [],
                    'confidence': 0.0,
                    'query': query,
                    'graph_enhanced': False
                }
            
            # 构建图谱增强的上下文
            context = self.build_graph_enhanced_context(retrieved_docs)
            
            # 生成提示词
            prompt = self.rag_service.generate_prompt(
                query, context, conversation_history
            )
            
            # 提取来源信息
            sources = []
            for doc in retrieved_docs[:3]:
                metadata = doc.get('metadata', {})
                source_info = {
                    'content': doc['content'][:200] + '...',
                    'source': metadata.get('source', '未知'),
                    'page': metadata.get('page', 'N/A'),
                    'score': doc.get('similarity_score', 0.0),
                    'graph_enhanced': doc.get('graph_enhanced', False)
                }
                
                # 添加图谱实体信息
                if doc.get('graph_entities'):
                    source_info['entities'] = doc['graph_entities']
                
                sources.append(source_info)
            
            # 计算置信度
            confidence = retrieved_docs[0].get('similarity_score', 0.0)
            
            # 统计图谱增强信息
            graph_stats = {
                'total_entities': sum(
                    len(doc.get('graph_entities', [])) 
                    for doc in retrieved_docs
                ),
                'total_relations': sum(
                    len(doc.get('entity_relations', [])) 
                    for doc in retrieved_docs
                ),
                'enhanced_docs': sum(
                    1 for doc in retrieved_docs 
                    if doc.get('graph_enhanced')
                )
            }
            
            logger.info(f'✅ Generated GraphRAG answer with confidence: {confidence:.2f}')
            logger.info(f'Graph stats: {graph_stats}')
            
            return {
                'answer': prompt,
                'sources': sources,
                'confidence': confidence,
                'query': query,
                'context': context,
                'retrieved_count': len(retrieved_docs),
                'graph_enhanced': True,
                'graph_stats': graph_stats
            }
        except Exception as e:
            logger.error(f'❌ Failed to answer with graph: {str(e)}')
            # 降级到普通RAG
            return self.rag_service.answer_question(
                query, use_hybrid_search, False, conversation_history
            )
    
    def explain_answer(
        self,
        query: str,
        answer: str
    ) -> Dict[str, Any]:
        """
        解释答案的来源和推理过程
        
        Args:
            query: 用户问题
            answer: 生成的答案
            
        Returns:
            解释信息
        """
        try:
            # 提取查询中的实体
            query_entities = self.graph_service.extract_entities(query)
            
            explanation = {
                'query': query,
                'entities_found': len(query_entities),
                'entities': [e['text'] for e in query_entities],
                'reasoning_path': []
            }
            
            # 为每个实体找到相关的图谱路径
            for entity in query_entities[:3]:
                context = self.graph_service.get_entity_context(entity['text'])
                if context:
                    explanation['reasoning_path'].append({
                        'entity': entity['text'],
                        'type': context.get('type', 'UNKNOWN'),
                        'related_entities': context.get('related_entities', [])[:5]
                    })
            
            logger.info('✅ Generated answer explanation')
            return explanation
        except Exception as e:
            logger.error(f'❌ Failed to explain answer: {str(e)}')
            return {}

# 创建全局单例
_graphrag_service = None

def get_graphrag_service() -> GraphRAGService:
    """获取GraphRAG服务单例"""
    global _graphrag_service
    if _graphrag_service is None:
        _graphrag_service = GraphRAGService()
    return _graphrag_service