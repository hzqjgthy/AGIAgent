"""
智能问答服务
整合RAG和GraphRAG，提供智能问答功能
"""
from typing import List, Dict, Optional, Tuple
import logging
from .rag.vector_store import get_vector_store
from .rag.embedding_service import get_embedding_service
from .graphrag.graph_store import get_graph_store
from .graphrag.entity_extractor import get_entity_extractor
from ..core.config import settings
import json

logger = logging.getLogger(__name__)


class QAService:
    """智能问答服务"""
    
    def __init__(self):
        """初始化问答服务"""
        self.vector_store = get_vector_store()
        self.embedding_service = get_embedding_service()
        self.graph_store = get_graph_store()
        self.entity_extractor = get_entity_extractor()
        self.top_k = settings.TOP_K_RETRIEVAL
        self.max_graph_depth = settings.MAX_GRAPH_DEPTH
    
    def answer_question(
        self,
        query: str,
        conversation_history: Optional[List[Dict]] = None,
        use_rag: bool = True,
        use_graphrag: bool = True
    ) -> Dict:
        """
        回答用户问题
        Args:
            query: 用户问题
            conversation_history: 对话历史
            use_rag: 是否使用RAG
            use_graphrag: 是否使用GraphRAG
        Returns:
            回答结果
        """
        try:
            # 从向量数据库检索相关文档
            rag_context = []
            rag_sources = []
            
            if use_rag:
                rag_results = self.vector_store.search(
                    query=query,
                    n_results=self.top_k
                )
                
                for result in rag_results:
                    rag_context.append(result['content'])
                    rag_sources.append({
                        'content': result['content'][:200] + '...',
                        'distance': result['distance'],
                        'metadata': result['metadata']
                    })
            
            # 从图数据库检索相关知识
            graph_context = []
            graph_entities = []
            graph_relations = []
            
            if use_graphrag:
                # 提取查询中的实体
                entities = self.entity_extractor.extract_entities(query)
                
                # 查找相关实体和关系
                for entity in entities[:3]:  # 只使用前3个实体
                    related = self.graph_store.find_related_entities(
                        entity_name=entity['name'],
                        max_depth=self.max_graph_depth
                    )
                    
                    for rel_entity in related:
                        graph_entities.append({
                            'name': rel_entity['name'],
                            'type': rel_entity['type'],
                            'distance': rel_entity['distance']
                        })
                        
                        # 查找实体间的关系路径
                        paths = self.graph_store.find_path(
                            source_name=entity['name'],
                            target_name=rel_entity['name'],
                            max_depth=self.max_graph_depth
                        )
                        
                        for path in paths:
                            graph_relations.append({
                                'path': path.get('path', []),
                                'relations': path.get('relations', []),
                                'length': path.get('length', 0)
                            })
                    
                    if related:
                        graph_context.append(
                            f'实体 {entity["name"]} 的相关知识: ' +
                            ', '.join([r['name'] for r in related[:5]])
                        )
            
            # 构建上下文
            context = self._build_context(
                rag_context=rag_context,
                graph_context=graph_context,
                query=query
            )
            
            # 生成回答（简化版，实际应该调用LLM）
            answer = self._generate_answer(
                query=query,
                context=context,
                conversation_history=conversation_history or []
            )
            
            # 计算置信度
            confidence = self._calculate_confidence(
                rag_sources=rag_sources,
                graph_entities=graph_entities
            )
            
            return {
                'answer': answer,
                'sources': rag_sources,
                'entities': graph_entities[:10],  # 限制返回数量
                'relations': graph_relations[:5],
                'confidence': confidence,
                'rag_enabled': use_rag,
                'graphrag_enabled': use_graphrag,
                'context_used': {
                    'rag_chunks': len(rag_context),
                    'graph_entities': len(graph_entities),
                    'graph_relations': len(graph_relations)
                }
            }
            
        except Exception as e:
            logger.error(f'问答失败: {e}')
            return {
                'answer': '抱歉，我遇到了一些问题。请稍后再试。',
                'error': str(e),
                'confidence': 0.0
            }
    
    def _build_context(
        self,
        rag_context: List[str],
        graph_context: List[str],
        query: str
    ) -> str:
        """
        构建完整上下文
        Args:
            rag_context: RAG检索的上下文
            graph_context: GraphRAG检索的上下文
            query: 用户查询
        Returns:
            完整上下文字符串
        """
        context_parts = []
        
        if rag_context:
            context_parts.append('相关文档内容:\n' + '\n'.join(rag_context))
        
        if graph_context:
            context_parts.append('相关知识图谱:\n' + '\n'.join(graph_context))
        
        return '\n\n'.join(context_parts)
    
    def _generate_answer(
        self,
        query: str,
        context: str,
        conversation_history: List[Dict]
    ) -> str:
        """
        生成回答
        Args:
            query: 用户查询
            context: 检索上下文
            conversation_history: 对话历史
        Returns:
            生成的回答
        """
        # 简化版回答生成
        # 在实际应用中，这里应该调用LLM API（如OpenAI）
        
        if not context:
            return '抱歉，我没有找到相关信息。能否换个问题或提供更多细节？'
        
        # 简单的规则匹配（实际应该使用LLM）
        answer_parts = []
        
        # 从上下文中提取关键信息
        if '相关文档内容' in context:
            answer_parts.append('根据文档资料，')
            
            # 提取前几个相关内容片段
            lines = context.split('\n')
            relevant_lines = [line for line in lines if len(line) > 20][:3]
            
            if relevant_lines:
                answer_parts.append(' '.join(relevant_lines[:1]))
        
        if '相关知识图谱' in context:
            answer_parts.append('从知识图谱中，我发现')
            
            # 提取实体信息
            entities = []
            for line in context.split('\n'):
                if '实体' in line and '的相关知识' in line:
                    entities.append(line.split('的相关知识')[0].replace('实体 ', ''))
            
            if entities:
                answer_parts.append(f'这些概念与{", ".join(entities[:3])}相关。')
        
        # 组合回答
        if answer_parts:
            return ''.join(answer_parts) + '\n\n如果您需要更详细的信息，请告诉我具体想了解哪方面。'
        else:
            return '我找到了一些相关信息，但需要更多信息来给出准确回答。您能提供更多细节吗？'
    
    def _calculate_confidence(
        self,
        rag_sources: List[Dict],
        graph_entities: List[Dict]
    ) -> float:
        """
        计算回答的置信度
        Args:
            rag_sources: RAG检索到的来源
            graph_entities: GraphRAG检索到的实体
        Returns:
            置信度分数 (0-1)
        """
        confidence = 0.0
        
        # 基于RAG来源的置信度
        if rag_sources:
            avg_distance = sum(s['distance'] for s in rag_sources) / len(rag_sources)
            # 距离越小，置信度越高
            rag_confidence = max(0, 1 - avg_distance)
            confidence += rag_confidence * 0.6
        
        # 基于图实体的置信度
        if graph_entities:
            # 实体距离越小，置信度越高
            avg_distance = sum(e.get('distance', 3) for e in graph_entities) / len(graph_entities)
            graph_confidence = max(0, 1 - avg_distance / 3)
            confidence += graph_confidence * 0.4
        
        return min(1.0, confidence)
    
    def index_document(
        self,
        file_path: str,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        索引文档到向量数据库和图数据库
        Args:
            file_path: 文档路径
            metadata: 元数据
        Returns:
            索引结果
        """
        try:
            from .rag.document_processor import get_document_processor
            
            processor = get_document_processor()
            
            # 处理文档
            chunks = processor.process_document(file_path, metadata)
            
            if not chunks:
                return {'success': False, 'error': '文档处理失败'}
            
            # 添加到向量数据库
            documents = [chunk['content'] for chunk in chunks]
            metadatas = [chunk['metadata'] for chunk in chunks]
            ids = [f'{file_path}_{chunk["chunk_index"]}' for chunk in chunks]
            
            vector_success = self.vector_store.add_documents(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            # 处理到图数据库
            graph_result = self.entity_extractor.process_text_and_update_graph(
                text=' '.join(documents),
                document_id=metadata.get('document_id') if metadata else None
            )
            
            return {
                'success': True,
                'vector_indexed': vector_success,
                'graph_updated': graph_result,
                'chunks_processed': len(chunks)
            }
            
        except Exception as e:
            logger.error(f'索引文档失败: {e}')
            return {'success': False, 'error': str(e)}
    
    def get_statistics(self) -> Dict:
        """
        获取系统统计信息
        Returns:
            统计信息
        """
        vector_stats = self.vector_store.get_collection_stats()
        graph_stats = self.graph_store.get_graph_statistics()
        
        return {
            'vector_store': vector_stats,
            'knowledge_graph': graph_stats
        }


# 全局单例
_qa_service: Optional[QAService] = None


def get_qa_service() -> QAService:
    """获取问答服务单例"""
    global _qa_service
    if _qa_service is None:
        _qa_service = QAService()
    return _qa_service