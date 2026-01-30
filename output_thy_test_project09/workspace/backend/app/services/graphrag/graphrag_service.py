"""
GraphRAG图检索增强生成服务
结合知识图谱进行智能检索和推理
"""
from typing import List, Dict, Any, Optional
import logging
from .graph_builder import graph_builder
from ...core.neo4j_client import neo4j_client
from ...core.config import settings

logger = logging.getLogger(__name__)


class GraphRAGService:
    """GraphRAG检索服务类"""
    
    def __init__(self):
        """初始化GraphRAG服务"""
        self.graph_builder = graph_builder
        self.neo4j = neo4j_client
        self.max_depth = settings.GRAPH_MAX_DEPTH
        self.max_nodes = settings.GRAPH_MAX_NODES
    
    async def graph_search(
        self,
        query: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        基于图谱的检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            检索结果列表
        """
        try:
            # 从查询中提取实体
            entities = await self._extract_query_entities(query)
            
            if not entities:
                logger.warning("未从查询中提取到实体，返回空结果")
                return []
            
            # 获取实体上下文
            results = []
            for entity in entities[:top_k]:
                context = await self.graph_builder.get_entity_context(
                    entity_name=entity,
                    depth=2
                )
                
                if context:
                    results.append({
                        'entity': entity,
                        'context': context,
                        'type': 'graph_context'
                    })
            
            logger.info(f"图谱检索找到 {len(results)} 个相关实体")
            return results
            
        except Exception as e:
            logger.error(f"图谱检索失败: {str(e)}")
            return []
    
    async def _extract_query_entities(self, query: str) -> List[str]:
        """
        从查询中提取实体名称
        
        Args:
            query: 查询文本
            
        Returns:
            实体名称列表
        """
        try:
            # 在图数据库中搜索匹配的实体
            cypher_query = """
            MATCH (n)
            WHERE n.name CONTAINS $search_text
            RETURN DISTINCT n.name AS name, n.type AS type
            ORDER BY n.name
            LIMIT 10
            """
            
            results = await self.neo4j.execute_query(
                cypher_query,
                {"search_text": query}
            )
            
            entities = [r['name'] for r in results]
            
            logger.info(f"从查询中提取了 {len(entities)} 个实体: {entities}")
            return entities
            
        except Exception as e:
            logger.error(f"提取查询实体失败: {str(e)}")
            return []
    
    async def find_path(
        self,
        source: str,
        target: str,
        max_depth: int = 3
    ) -> List[Dict[str, Any]]:
        """
        查找两个实体之间的路径
        
        Args:
            source: 源实体
            target: 目标实体
            max_depth: 最大深度
            
        Returns:
            路径列表
        """
        try:
            paths = await self.neo4j.find_path(
                start_node_id=source,
                end_node_id=target,
                max_depth=max_depth
            )
            
            logger.info(f"找到 {len(paths)} 条路径")
            return paths
            
        except Exception as e:
            logger.error(f"查找路径失败: {str(e)}")
            return []
    
    async def traverse_and_explain(
        self,
        entity_name: str,
        query_type: str = "all"
    ) -> Dict[str, Any]:
        """
        遍历图谱并生成解释
        
        Args:
            entity_name: 起始实体名称
            query_type: 查询类型 (all, incoming, outgoing)
            
        Returns:
            解释信息
        """
        try:
            # 获取实体节点
            entity_query = """
            MATCH (n {name: $entity_name})
            RETURN n
            LIMIT 1
            """
            entity_result = await self.neo4j.execute_query(
                entity_query,
                {"entity_name": entity_name}
            )
            
            if not entity_result:
                return {}
            
            entity = entity_result[0]['n']
            node_id = entity.get('id')
            
            # 获取邻居
            direction = 'both' if query_type == 'all' else query_type
            neighbors = await self.neo4j.get_node_neighbors(
                node_id=node_id,
                direction=direction,
                depth=1
            )
            
            # 构建解释
            explanation = self._build_explanation(
                entity=entity,
                neighbors=neighbors
            )
            
            return explanation
            
        except Exception as e:
            logger.error(f"遍历图谱失败: {str(e)}")
            return {}
    
    def _build_explanation(
        self,
        entity: Dict[str, Any],
        neighbors: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """构建解释信息"""
        entity_name = entity.get('name', '未知实体')
        entity_type = entity.get('type', '未知类型')
        
        # 分类邻居
        incoming = []
        outgoing = []
        
        for neighbor in neighbors:
            rel_info = neighbor.get('r', {})
            node_info = neighbor.get('n', {})
            
            rel_data = {
                'relation': rel_info.get('type', '相关'),
                'entity': node_info.get('name', '未知'),
                'entity_type': node_info.get('type', '未知')
            }
            
            # 根据关系方向分类（简化处理）
            if rel_info.get('type') in ['SOLVES', 'CONTAINS']:
                outgoing.append(rel_data)
            else:
                incoming.append(rel_data)
        
        return {
            'entity': entity_name,
            'entity_type': entity_type,
            'description': f"{entity_name}是一个{entity_type}实体",
            'connections': {
                'related_from': incoming,
                'related_to': outgoing
            },
            'total_connections': len(incoming) + len(outgoing)
        }
    
    async def query(
        self,
        question: str,
        chat_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        完整的GraphRAG查询流程
        
        Args:
            question: 用户问题
            chat_history: 聊天历史
            
        Returns:
            包含答案和图谱信息的字典
        """
        try:
            # 执行图谱检索
            graph_results = await self.graph_search(question)
            
            if not graph_results:
                return {
                    'answer': f"在知识图谱中没有找到关于'{question}'的相关信息。",
                    'graph_data': None,
                    'entities_found': 0
                }
            
            # 构建上下文
            context = self._build_graph_context(graph_results)
            
            # 生成答案（结合图谱信息）
            answer = self._generate_graph_answer(question, context)
            
            return {
                'answer': answer,
                'graph_data': graph_results,
                'entities_found': len(graph_results),
                'context': context
            }
            
        except Exception as e:
            logger.error(f"GraphRAG查询失败: {str(e)}")
            return {
                'answer': '抱歉，图谱查询过程中出现错误。',
                'graph_data': None,
                'entities_found': 0
            }
    
    def _build_graph_context(
        self,
        graph_results: List[Dict[str, Any]]
    ) -> str:
        """构建图谱上下文字符串"""
        context_parts = []
        
        for result in graph_results:
            entity = result.get('entity', '未知实体')
            context_data = result.get('context', {})
            
            context_parts.append(f"实体: {entity}")
            
            neighbors = context_data.get('neighbors', [])
            if neighbors:
                neighbor_info = []
                for neighbor in neighbors[:5]:
                    neighbor_name = neighbor.get('name', '未知')
                    neighbor_type = neighbor.get('type', '未知')
                    neighbor_info.append(f"{neighbor_name}({neighbor_type})")
                
                context_parts.append(f"  相关实体: {', '.join(neighbor_info)}")
        
        return "\n".join(context_parts)
    
    def _generate_graph_answer(
        self,
        question: str,
        context: str
    ) -> str:
        """
        基于图谱上下文生成答案
        
        Args:
            question: 用户问题
            context: 图谱上下文
            
        Returns:
            生成的答案
        """
        # 这里可以集成LLM，目前使用规则生成
        answer = f"根据知识图谱的信息，{context}\n\n"
        answer += f"以上是与您的问题'{question}'相关的知识图谱信息。"
        
        return answer
    
    async def hybrid_search(
        self,
        query: str,
        rag_results: List[Dict[str, Any]],
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        混合检索：结合RAG和GraphRAG
        
        Args:
            query: 查询文本
            rag_results: RAG检索结果
            top_k: 返回结果数量
            
        Returns:
            混合检索结果
        """
        try:
            # 执行图谱检索
            graph_results = await self.graph_search(query, top_k)
            
            # 合并结果
            combined_results = {
                'rag_results': rag_results,
                'graph_results': graph_results,
                'query': query,
                'has_rag': len(rag_results) > 0,
                'has_graph': len(graph_results) > 0
            }
            
            # 计算综合得分
            combined_results['score'] = self._calculate_hybrid_score(
                rag_results,
                graph_results
            )
            
            return combined_results
            
        except Exception as e:
            logger.error(f"混合检索失败: {str(e)}")
            return {
                'rag_results': rag_results,
                'graph_results': [],
                'query': query,
                'has_rag': len(rag_results) > 0,
                'has_graph': False,
                'score': 0
            }
    
    def _calculate_hybrid_score(
        self,
        rag_results: List[Dict[str, Any]],
        graph_results: List[Dict[str, Any]]
    ) -> float:
        """计算混合检索得分"""
        # 简单的得分计算：RAG结果数量 + Graph结果数量
        # 实际应用中可以使用更复杂的算法
        rag_score = len(rag_results) * 0.6
        graph_score = len(graph_results) * 0.4
        
        return rag_score + graph_score
    
    async def add_knowledge(
        self,
        text: str,
        document_id: Optional[int] = None
    ) -> Dict[str, int]:
        """
        添加知识到图谱
        
        Args:
            text: 文本内容
            document_id: 文档ID
            
        Returns:
            添加统计信息
        """
        return await self.graph_builder.build_graph_from_text(text, document_id)
    
    async def get_stats(self) -> Dict[str, Any]:
        """获取图谱统计信息"""
        try:
            # 统计节点数
            node_count_query = """
            MATCH (n)
            RETURN count(n) AS count
            """
            node_result = await self.neo4j.execute_query(node_count_query, {})
            node_count = node_result[0]['count'] if node_result else 0
            
            # 统计关系数
            rel_count_query = """
            MATCH ()-[r]->()
            RETURN count(r) AS count
            """
            rel_result = await self.neo4j.execute_query(rel_count_query, {})
            rel_count = rel_result[0]['count'] if rel_result else 0
            
            return {
                'total_nodes': node_count,
                'total_relations': rel_count
            }
            
        except Exception as e:
            logger.error(f"获取图谱统计失败: {str(e)}")
            return {
                'total_nodes': 0,
                'total_relations': 0
            }


# 创建全局GraphRAG服务实例
graphrag_service = GraphRAGService()