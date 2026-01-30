"""
GraphRAG检索器
基于知识图谱的检索和推理
"""

from typing import List, Dict, Any, Optional
import logging

from app.core.config import settings
from .knowledge_graph import get_knowledge_graph

logger = logging.getLogger(__name__)


class GraphRetriever:
    """图谱检索器"""
    
    def __init__(self):
        """初始化图谱检索器"""
        self.kg = get_knowledge_graph()
        self.max_hops = settings.GRAPH_MAX_HOPS
        self.top_k_entities = settings.GRAPH_TOP_K_ENTITIES
        
        logger.info("GraphRAG检索器初始化完成")
    
    def extract_entities(self, query: str) -> List[str]:
        """
        从查询中提取实体
        
        Args:
            query: 查询文本
            
        Returns:
            实体列表
        """
        try:
            # 简单的实体提取（实际应用中应使用NER）
            # 这里使用关键词匹配
            
            entities = []
            
            # 搜索可能相关的实体
            search_results = self.kg.search_entities(
                query=query,
                limit=self.top_k_entities
            )
            
            for result in search_results:
                entities.append(result['id'])
            
            logger.debug(f"从查询中提取到 {len(entities)} 个实体")
            return entities
            
        except Exception as e:
            logger.error(f"实体提取失败: {str(e)}")
            return []
    
    def retrieve_context(
        self,
        query: str,
        max_depth: int = 2
    ) -> Dict[str, Any]:
        """
        基于图谱检索上下文
        
        Args:
            query: 查询文本
            max_depth: 最大遍历深度
            
        Returns:
            检索到的上下文信息
        """
        try:
            # 提取实体
            entities = self.extract_entities(query)
            
            if not entities:
                return {
                    'entities': [],
                    'relations': [],
                    'paths': [],
                    'context': "未找到相关实体"
                }
            
            # 收集所有相关实体和关系
            all_entities = {}  # entity_id -> entity_info
            all_relations = []
            all_paths = []
            
            for entity_id in entities:
                # 获取邻居节点
                neighbors = self.kg.get_neighbors(
                    entity_id=entity_id,
                    direction='both',
                    limit=20
                )
                
                # 添加实体
                for neighbor in neighbors['both']:
                    if neighbor['id'] not in all_entities:
                        all_entities[neighbor['id']] = {
                            'id': neighbor['id'],
                            'name': neighbor['name'],
                            'type': neighbor['type']
                        }
                    
                    # 添加关系
                    all_relations.append({
                        'source': entity_id,
                        'target': neighbor['id'],
                        'relation': neighbor['relation']
                    })
                
                # 尝试找到实体间的路径
                for other_entity_id in entities:
                    if entity_id != other_entity_id:
                        paths = self.kg.find_paths(
                            start_entity=entity_id,
                            end_entity=other_entity_id,
                            max_hops=max_depth
                        )
                        all_paths.extend(paths)
            
            # 构建上下文文本
            context_parts = []
            
            if all_entities:
                context_parts.append("相关实体：")
                for entity_id, entity_info in all_entities.items():
                    context_parts.append(
                        f"- {entity_info['name']} ({entity_info['type']})"
                    )
            
            if all_relations:
                context_parts.append("\n实体关系：")
                for relation in all_relations[:10]:  # 限制显示数量
                    context_parts.append(
                        f"- {relation['source']} --[{relation['relation']}]--> {relation['target']}"
                    )
            
            context_text = "\n".join(context_parts) if context_parts else "未找到相关上下文"
            
            return {
                'entities': list(all_entities.values()),
                'relations': all_relations,
                'paths': all_paths,
                'context': context_text
            }
            
        except Exception as e:
            logger.error(f"图谱上下文检索失败: {str(e)}")
            return {
                'entities': [],
                'relations': [],
                'paths': [],
                'context': "检索失败"
            }
    
    def multi_hop_query(
        self,
        start_entity: str,
        query_type: str,
        max_hops: int = 3
    ) -> List[Dict[str, Any]]:
        """
        多跳查询
        
        Args:
            start_entity: 起始实体
            query_type: 查询类型
            max_hops: 最大跳数
            
        Returns:
            查询结果
        """
        try:
            # 获取起始实体的邻居
            neighbors = self.kg.get_neighbors(
                entity_id=start_entity,
                direction='out',
                limit=20
            )
            
            results = []
            
            # 简单的多跳查询逻辑
            # 实际应用中可以根据query_type实现不同的查询策略
            for neighbor in neighbors['out']:
                result = {
                    'entity': neighbor,
                    'relation': neighbor['relation'],
                    'hops': 1
                }
                results.append(result)
                
                # 如果需要多跳，继续探索
                if max_hops > 1:
                    sub_neighbors = self.kg.get_neighbors(
                        entity_id=neighbor['id'],
                        direction='out',
                        limit=10
                    )
                    for sub_neighbor in sub_neighbors['out']:
                        results.append({
                            'entity': sub_neighbor,
                            'relation': f"{neighbor['relation']} -> {sub_neighbor['relation']}",
                            'hops': 2
                        })
            
            return results[:20]  # 限制返回数量
            
        except Exception as e:
            logger.error(f"多跳查询失败: {str(e)}")
            return []
    
    def explain_answer(
        self,
        question: str,
        answer: str,
        graph_context: Dict[str, Any]
    ) -> str:
        """
        使用图谱信息解释答案
        
        Args:
            question: 问题
            answer: 答案
            graph_context: 图谱上下文
            
        Returns:
            带解释的答案
        """
        try:
            explanation_parts = [answer]
            
            # 添加实体信息
            if graph_context.get('entities'):
                explanation_parts.append("\n\n相关信息：")
                for entity in graph_context['entities'][:5]:
                    explanation_parts.append(f"- {entity['name']}: {entity['type']}")
            
            # 添加路径信息（如果有）
            if graph_context.get('paths'):
                explanation_parts.append("\n\n关联路径：")
                for path in graph_context['paths'][:3]:
                    path_str = " -> ".join([node.get('name', node.get('id', '')) for node in path])
                    explanation_parts.append(f"- {path_str}")
            
            return "\n".join(explanation_parts)
            
        except Exception as e:
            logger.error(f"解释答案失败: {str(e)}")
            return answer
    
    def enhance_rag_with_graph(
        self,
        query: str,
        rag_context: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        使用图谱增强RAG检索结果
        
        Args:
            query: 查询
            rag_context: RAG检索结果
            
        Returns:
            增强后的检索结果
        """
        try:
            # 获取图谱上下文
            graph_context = self.retrieve_context(query)
            
            # 如果图谱没有找到实体，直接返回原始RAG结果
            if not graph_context['entities']:
                return rag_context
            
            # 对RAG结果进行重排序
            # 如果RAG结果中包含图谱实体，提高其分数
            entity_names = set(e['name'] for e in graph_context['entities'])
            
            for doc in rag_context:
                content = doc.get('content', '')
                metadata = doc.get('metadata', {})
                
                # 检查文档内容是否包含图谱实体
                boost = 0
                for entity_name in entity_names:
                    if entity_name in content:
                        boost += 0.1
                
                # 应用提升
                doc['score'] = min(1.0, doc.get('score', 0) + boost)
                
                # 添加图谱上下文
                doc['graph_context'] = graph_context['context']
            
            # 重新排序
            enhanced_context = sorted(
                rag_context,
                key=lambda x: x.get('score', 0),
                reverse=True
            )
            
            return enhanced_context
            
        except Exception as e:
            logger.error(f"图谱增强失败: {str(e)}")
            return rag_context
    
    def build_answer_from_graph(
        self,
        query: str,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        完全基于图谱构建答案
        
        Args:
            query: 查询
            chat_history: 对话历史
            
        Returns:
            答案和上下文
        """
        try:
            # 检索图谱上下文
            graph_context = self.retrieve_context(query)
            
            # 构建答案
            if not graph_context['entities']:
                answer = "抱歉，我在知识库中没有找到与您的问题相关的信息。"
            else:
                # 基于图谱信息生成简单答案
                entities_desc = ", ".join([
                    f"{e['name']}({e['type']})"
                    for e in graph_context['entities'][:5]
                ])
                
                answer = f"根据知识图谱，我找到了以下相关信息：{entities_desc}。"
                
                if graph_context['relations']:
                    relations_desc = "; ".join([
                        f"{r['source']} {r['relation']} {r['target']}"
                        for r in graph_context['relations'][:3]
                    ])
                    answer += f" 它们之间的关系包括：{relations_desc}。"
            
            return {
                'answer': answer,
                'sources': [],
                'confidence': 0.7 if graph_context['entities'] else 0.3,
                'graph_context': graph_context
            }
            
        except Exception as e:
            logger.error(f"从图谱构建答案失败: {str(e)}")
            return {
                'answer': "抱歉，处理您的请求时出现了问题。",
                'sources': [],
                'confidence': 0.0,
                'graph_context': {}
            }


# 全局单例
_graph_retriever: Optional[GraphRetriever] = None


def get_graph_retriever() -> GraphRetriever:
    """获取图谱检索器单例"""
    global _graph_retriever
    if _graph_retriever is None:
        _graph_retriever = GraphRetriever()
    return _graph_retriever