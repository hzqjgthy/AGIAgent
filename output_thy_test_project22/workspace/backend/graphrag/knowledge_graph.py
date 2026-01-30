"""
知识图谱管理
使用Neo4j实现GraphRAG
"""

from typing import List, Dict, Any, Optional, Tuple
import logging
from neo4j import GraphDatabase
import networkx as nx
from collections import defaultdict

from app.core.config import settings

logger = logging.getLogger(__name__)


class KnowledgeGraph:
    """知识图谱管理器"""
    
    def __init__(self):
        """初始化知识图谱"""
        self.driver = None
        self._connect()
        
        # 用于本地图计算（当Neo4j不可用时）
        self.local_graph = nx.DiGraph()
        
    def _connect(self):
        """连接Neo4j"""
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            # 测试连接
            with self.driver.session() as session:
                result = session.run("RETURN 1 as test")
                result.single()
            logger.info("成功连接到Neo4j数据库")
        except Exception as e:
            logger.warning(f"无法连接Neo4j: {str(e)}，将使用本地图存储")
            self.driver = None
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
    
    def add_entity(
        self,
        entity_id: str,
        entity_name: str,
        entity_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        添加实体节点
        
        Args:
            entity_id: 实体ID
            entity_name: 实体名称
            entity_type: 实体类型
            properties: 实体属性
            
        Returns:
            是否成功
        """
        try:
            if self.driver:
                with self.driver.session() as session:
                    query = """
                    MERGE (e:Entity {id: $id})
                    SET e.name = $name,
                        e.type = $type,
                        e.properties = $props
                    """
                    session.run(
                        query,
                        id=entity_id,
                        name=entity_name,
                        type=entity_type,
                        props=properties or {}
                    )
            else:
                # 使用本地图
                self.local_graph.add_node(
                    entity_id,
                    name=entity_name,
                    type=entity_type,
                    properties=properties or {}
                )
            
            logger.debug(f"添加实体: {entity_name} ({entity_type})")
            return True
            
        except Exception as e:
            logger.error(f"添加实体失败: {str(e)}")
            return False
    
    def add_relation(
        self,
        source_id: str,
        target_id: str,
        relation_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        添加关系
        
        Args:
            source_id: 源实体ID
            target_id: 目标实体ID
            relation_type: 关系类型
            properties: 关系属性
            
        Returns:
            是否成功
        """
        try:
            if self.driver:
                with self.driver.session() as session:
                    query = """
                    MATCH (source:Entity {id: $source_id})
                    MATCH (target:Entity {id: $target_id})
                    MERGE (source)-[r:RELATION]->(target)
                    SET r.type = $rel_type,
                        r.properties = $props
                    """
                    session.run(
                        query,
                        source_id=source_id,
                        target_id=target_id,
                        rel_type=relation_type,
                        props=properties or {}
                    )
            else:
                # 使用本地图
                self.local_graph.add_edge(
                    source_id,
                    target_id,
                    relation=relation_type,
                    properties=properties or {}
                )
            
            logger.debug(f"添加关系: {source_id} -> {target_id} ({relation_type})")
            return True
            
        except Exception as e:
            logger.error(f"添加关系失败: {str(e)}")
            return False
    
    def search_entities(
        self,
        query: str,
        entity_type: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        搜索实体
        
        Args:
            query: 搜索查询
            entity_type: 实体类型过滤
            limit: 返回数量限制
            
        Returns:
            实体列表
        """
        try:
            if self.driver:
                with self.driver.session() as session:
                    if entity_type:
                        cypher_query = """
                        MATCH (e:Entity)
                        WHERE e.type = $type 
                        AND (e.name CONTAINS $query OR e.id CONTAINS $query)
                        RETURN e.name as name, e.type as type, e.id as id, 
                               e.properties as properties
                        LIMIT $limit
                        """
                        results = session.run(
                            cypher_query,
                            type=entity_type,
                            query=query,
                            limit=limit
                        )
                    else:
                        cypher_query = """
                        MATCH (e:Entity)
                        WHERE e.name CONTAINS $query OR e.id CONTAINS $query
                        RETURN e.name as name, e.type as type, e.id as id,
                               e.properties as properties
                        LIMIT $limit
                        """
                        results = session.run(cypher_query, query=query, limit=limit)
                    
                    entities = []
                    for record in results:
                        entities.append({
                            'name': record['name'],
                            'type': record['type'],
                            'id': record['id'],
                            'properties': dict(record['properties'])
                        })
                    
                    return entities
            else:
                # 本地图搜索
                entities = []
                for node_id, node_data in self.local_graph.nodes(data=True):
                    name = node_data.get('name', '')
                    node_type = node_data.get('type', '')
                    
                    if query.lower() in name.lower():
                        if entity_type is None or node_type == entity_type:
                            entities.append({
                                'id': node_id,
                                'name': name,
                                'type': node_type,
                                'properties': node_data.get('properties', {})
                            })
                            if len(entities) >= limit:
                                break
                
                return entities
                
        except Exception as e:
            logger.error(f"搜索实体失败: {str(e)}")
            return []
    
    def find_paths(
        self,
        start_entity: str,
        end_entity: str,
        max_hops: int = 3
    ) -> List[List[Dict[str, str]]]:
        """
        查找实体间的路径
        
        Args:
            start_entity: 起始实体ID
            end_entity: 目标实体ID
            max_hops: 最大跳数
            
        Returns:
            路径列表
        """
        try:
            if self.driver:
                with self.driver.session() as session:
                    query = """
                    MATCH path = shortestPath(
                        (start:Entity {id: $start})-[*1..{max_hops}]-(end:Entity {id: $end})
                    )
                    RETURN [node in nodes(path) | {
                        id: node.id, name: node.name, type: node.type
                    }] as path
                    LIMIT 5
                    """
                    results = session.run(
                        query,
                        start=start_entity,
                        end=end_entity,
                        max_hops=max_hops
                    )
                    
                    paths = []
                    for record in results:
                        paths.append(record['path'])
                    
                    return paths
            else:
                # 本地图路径查找
                try:
                    paths = []
                    for path in nx.all_simple_paths(
                        self.local_graph,
                        start_entity,
                        end_entity,
                        cutoff=max_hops
                    ):
                        path_nodes = []
                        for node_id in path:
                            node_data = self.local_graph.nodes[node_id]
                            path_nodes.append({
                                'id': node_id,
                                'name': node_data.get('name', node_id),
                                'type': node_data.get('type', 'unknown')
                            })
                        paths.append(path_nodes)
                        if len(paths) >= 5:
                            break
                    return paths
                except nx.NetworkXNoPath:
                    return []
                    
        except Exception as e:
            logger.error(f"查找路径失败: {str(e)}")
            return []
    
    def get_neighbors(
        self,
        entity_id: str,
        direction: str = "both",
        limit: int = 20
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        获取实体的邻居节点
        
        Args:
            entity_id: 实体ID
            direction: 方向 (in/out/both)
            limit: 数量限制
            
        Returns:
            邻居节点和关系
        """
        try:
            neighbors = {'in': [], 'out': [], 'both': []}
            
            if self.driver:
                with self.driver.session() as session:
                    if direction in ['in', 'both']:
                        query_in = """
                        MATCH (e:Entity {id: $id})<-[r:RELATION]-(neighbor:Entity)
                        RETURN neighbor.name as name, neighbor.type as type, 
                               neighbor.id as id, r.type as relation
                        LIMIT $limit
                        """
                        results = session.run(query_in, id=entity_id, limit=limit)
                        for record in results:
                            neighbors['in'].append({
                                'name': record['name'],
                                'type': record['type'],
                                'id': record['id'],
                                'relation': record['relation']
                            })
                    
                    if direction in ['out', 'both']:
                        query_out = """
                        MATCH (e:Entity {id: $id})-[r:RELATION]->(neighbor:Entity)
                        RETURN neighbor.name as name, neighbor.type as type,
                               neighbor.id as id, r.type as relation
                        LIMIT $limit
                        """
                        results = session.run(query_out, id=entity_id, limit=limit)
                        for record in results:
                            neighbors['out'].append({
                                'name': record['name'],
                                'type': record['type'],
                                'id': record['id'],
                                'relation': record['relation']
                            })
                    
                    neighbors['both'] = neighbors['in'] + neighbors['out']
                    
            else:
                # 本地图邻居查找
                if direction in ['out', 'both']:
                    for _, target_id, edge_data in self.local_graph.out_edges(entity_id, data=True):
                        target_data = self.local_graph.nodes[target_id]
                        neighbors['out'].append({
                            'id': target_id,
                            'name': target_data.get('name', target_id),
                            'type': target_data.get('type', 'unknown'),
                            'relation': edge_data.get('relation', 'related_to')
                        })
                
                if direction in ['in', 'both']:
                    for source_id, _, edge_data in self.local_graph.in_edges(entity_id, data=True):
                        source_data = self.local_graph.nodes[source_id]
                        neighbors['in'].append({
                            'id': source_id,
                            'name': source_data.get('name', source_id),
                            'type': source_data.get('type', 'unknown'),
                            'relation': edge_data.get('relation', 'related_to')
                        })
                
                neighbors['both'] = neighbors['in'] + neighbors['out']
            
            return neighbors
            
        except Exception as e:
            logger.error(f"获取邻居失败: {str(e)}")
            return {'in': [], 'out': [], 'both': []}
    
    def build_graph_from_text(self, text: str) -> bool:
        """
        从文本构建知识图谱（简单的实体提取）
        
        Args:
            text: 输入文本
            
        Returns:
            是否成功
        """
        try:
            import re
            
            # 简单的实体识别（实际应用中应使用NER模型）
            # 这里使用简单的规则提取
            
            # 提取产品/服务关键词
            keywords = {
                '产品': ['产品', '服务', '套餐', '会员', '订阅'],
                '问题': ['问题', '错误', '故障', '异常', '失败'],
                '功能': ['功能', '特性', '支持', '可以', '能够'],
            }
            
            sentences = re.split(r'[。！？\n]', text)
            
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                
                # 简单的实体和关系提取
                for category, kw_list in keywords.items():
                    for keyword in kw_list:
                        if keyword in sentence:
                            entity_id = f"{category}_{keyword}"
                            self.add_entity(
                                entity_id=entity_id,
                                entity_name=keyword,
                                entity_type=category,
                                properties={'context': sentence}
                            )
            
            logger.info("从文本构建知识图谱完成")
            return True
            
        except Exception as e:
            logger.error(f"从文本构建图谱失败: {str(e)}")
            return False
    
    def get_graph_stats(self) -> Dict[str, Any]:
        """获取图谱统计信息"""
        try:
            if self.driver:
                with self.driver.session() as session:
                    stats = {}
                    
                    # 节点数量
                    result = session.run("MATCH (n) RETURN count(n) as count")
                    stats['total_nodes'] = result.single()['count']
                    
                    # 边数量
                    result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
                    stats['total_edges'] = result.single()['count']
                    
                    # 节点类型分布
                    result = session.run("""
                        MATCH (n) 
                        RETURN n.type as type, count(n) as count
                        ORDER BY count DESC
                        LIMIT 10
                    """)
                    stats['node_types'] = [
                        {'type': record['type'], 'count': record['count']}
                        for record in result
                    ]
                    
                    return stats
            else:
                return {
                    'total_nodes': self.local_graph.number_of_nodes(),
                    'total_edges': self.local_graph.number_of_edges(),
                    'node_types': []
                }
                
        except Exception as e:
            logger.error(f"获取图谱统计失败: {str(e)}")
            return {'total_nodes': 0, 'total_edges': 0, 'node_types': []}


# 全局单例
_knowledge_graph: Optional[KnowledgeGraph] = None


def get_knowledge_graph() -> KnowledgeGraph:
    """获取知识图谱单例"""
    global _knowledge_graph
    if _knowledge_graph is None:
        _knowledge_graph = KnowledgeGraph()
    return _knowledge_graph