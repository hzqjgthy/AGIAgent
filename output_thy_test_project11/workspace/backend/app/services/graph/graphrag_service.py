import os
from typing import List, Dict, Any, Optional, Tuple
import networkx as nx
from neo4j import GraphDatabase
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json

from backend.app.core.config import settings

class GraphRAGService:
    """GraphRAG知识图谱服务"""
    
    def __init__(self):
        self.driver = None
        self.nx_graph = nx.DiGraph()
        self.executor = ThreadPoolExecutor(max_workers=4)
        self._initialize()
    
    def _initialize(self):
        """初始化GraphRAG服务"""
        try:
            # 初始化Neo4j连接
            if settings.NEO4J_URI:
                self.driver = GraphDatabase.driver(
                    settings.NEO4J_URI,
                    auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
                )
                print('Neo4j连接成功')
            else:
                print('Neo4j未配置，使用NetworkX')
            
            print('GraphRAG服务初始化成功')
        except Exception as e:
            print(f'GraphRAG服务初始化失败: {str(e)}')
    
    async def add_entity(self, name: str, entity_type: str, description: str = '', metadata: Dict = None) -> str:
        """添加实体节点"""
        try:
            entity_id = f'entity_{name}_{entity_type}'
            
            # 添加到NetworkX图
            self.nx_graph.add_node(
                entity_id,
                name=name,
                entity_type=entity_type,
                description=description,
                metadata=metadata or {}
            )
            
            # 如果有Neo4j，也添加到Neo4j
            if self.driver:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    self.executor,
                    self._add_entity_to_neo4j,
                    name, entity_type, description, metadata
                )
            
            return entity_id
        except Exception as e:
            print(f'添加实体失败: {str(e)}')
            return ''
    
    def _add_entity_to_neo4j(self, name: str, entity_type: str, description: str, metadata: Dict):
        """添加实体到Neo4j"""
        with self.driver.session() as session:
            session.run(
                'MERGE (e:Entity {name: $name, type: $type}) '
                'SET e.description = $description, e.metadata = $metadata',
                name=name, type=entity_type, description=description, metadata=json.dumps(metadata or {})
            )
    
    async def add_relation(self, source_entity: str, target_entity: str, 
                          relation_type: str, weight: float = 1.0, metadata: Dict = None) -> bool:
        """添加实体关系"""
        try:
            # 添加到NetworkX图
            self.nx_graph.add_edge(
                source_entity,
                target_entity,
                relation_type=relation_type,
                weight=weight,
                metadata=metadata or {}
            )
            
            # 如果有Neo4j，也添加到Neo4j
            if self.driver:
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(
                    self.executor,
                    self._add_relation_to_neo4j,
                    source_entity, target_entity, relation_type, weight, metadata
                )
            
            return True
        except Exception as e:
            print(f'添加关系失败: {str(e)}')
            return False
    
    def _add_relation_to_neo4j(self, source: str, target: str, relation_type: str, weight: float, metadata: Dict):
        """添加关系到Neo4j"""
        with self.driver.session() as session:
            session.run(
                'MATCH (s:Entity {name: $source}) '
                'MATCH (t:Entity {name: $target}) '
                'MERGE (s)-[r:RELATES_TO]->(t) '
                'SET r.type = $type, r.weight = $weight, r.metadata = $metadata',
                source=source, target=target, type=relation_type, weight=weight, metadata=json.dumps(metadata or {})
            )
    
    async def extract_entities_and_relations(self, text: str) -> Dict[str, List]:
        """从文本中提取实体和关系（简化版）"""
        try:
            # 这里简化处理，实际应该使用NER模型
            entities = []
            relations = []
            
            # 简单的关键词提取作为实体
            words = text.split()
            for i, word in enumerate(words):
                if len(word) > 2:  # 简单过滤
                    entities.append({
                        'name': word,
                        'type': 'keyword',
                        'description': f'关键词: {word}',
                        'confidence': 0.8
                    })
            
            # 简单的共现关系
            for i in range(len(entities) - 1):
                relations.append({
                    'source': entities[i]['name'],
                    'target': entities[i + 1]['name'],
                    'type': 'co_occurs',
                    'weight': 1.0,
                    'confidence': 0.7
                })
            
            return {
                'entities': entities[:10],  # 限制数量
                'relations': relations[:10]
            }
        except Exception as e:
            print(f'提取实体关系失败: {str(e)}')
            return {'entities': [], 'relations': []}
    
    async def graph_search(self, entity_name: str, depth: int = 2) -> List[Dict]:
        """基于图谱的搜索"""
        try:
            results = []
            
            # 在NetworkX图中搜索
            if entity_name in [data.get('name', '') for _, data in self.nx_graph.nodes(data=True)]:
                # 找到节点
                target_nodes = [n for n, d in self.nx_graph.nodes(data=True) if d.get('name') == entity_name]
                
                if target_nodes:
                    source = target_nodes[0]
                    # 获取邻居
                    neighbors = list(self.nx_graph.neighbors(source))
                    
                    for neighbor in neighbors[:10]:  # 限制数量
                        edge_data = self.nx_graph.get_edge_data(source, neighbor)
                        node_data = self.nx_graph.nodes[neighbor]
                        
                        results.append({
                            'entity': node_data.get('name', neighbor),
                            'type': node_data.get('entity_type', 'unknown'),
                            'relation': edge_data.get('relation_type', 'related'),
                            'description': node_data.get('description', ''),
                            'weight': edge_data.get('weight', 1.0)
                        })
            
            return results
        except Exception as e:
            print(f'图谱搜索失败: {str(e)}')
            return []
    
    async def get_graph_statistics(self) -> Dict[str, Any]:
        """获取图谱统计信息"""
        try:
            stats = {
                'total_nodes': self.nx_graph.number_of_nodes(),
                'total_edges': self.nx_graph.number_of_edges(),
                'node_types': {},
                'relation_types': {}
            }
            
            # 统计节点类型
            for _, data in self.nx_graph.nodes(data=True):
                node_type = data.get('entity_type', 'unknown')
                stats['node_types'][node_type] = stats['node_types'].get(node_type, 0) + 1
            
            # 统计关系类型
            for _, _, data in self.nx_graph.edges(data=True):
                rel_type = data.get('relation_type', 'unknown')
                stats['relation_types'][rel_type] = stats['relation_types'].get(rel_type, 0) + 1
            
            return stats
        except Exception as e:
            print(f'获取图谱统计失败: {str(e)}')
            return {}
    
    async def find_shortest_path(self, source: str, target: str) -> List[str]:
        """查找两个实体之间的最短路径"""
        try:
            if nx.has_path(self.nx_graph, source, target):
                path = nx.shortest_path(self.nx_graph, source, target)
                return path
            return []
        except Exception as e:
            print(f'查找路径失败: {str(e)}')
            return []
    
    async def get_subgraph(self, center_entity: str, radius: int = 2) -> Dict[str, Any]:
        """获取以某个实体为中心的子图"""
        try:
            if center_entity not in self.nx_graph:
                return {'nodes': [], 'edges': []}
            
            # 获取子图
            subgraph = nx.ego_graph(self.nx_graph, center_entity, radius=radius)
            
            nodes = []
            edges = []
            
            for node, data in subgraph.nodes(data=True):
                nodes.append({
                    'id': node,
                    'name': data.get('name', node),
                    'type': data.get('entity_type', 'unknown'),
                    'description': data.get('description', '')
                })
            
            for source, target, data in subgraph.edges(data=True):
                edges.append({
                    'source': source,
                    'target': target,
                    'type': data.get('relation_type', 'related'),
                    'weight': data.get('weight', 1.0)
                })
            
            return {
                'nodes': nodes,
                'edges': edges
            }
        except Exception as e:
            print(f'获取子图失败: {str(e)}')
            return {'nodes': [], 'edges': []}
    
    async def hybrid_search(self, query: str, rag_results: List[Dict]) -> List[Dict]:
        """混合搜索：结合RAG和GraphRAG"""
        try:
            # 从RAG结果中提取实体
            entities = await self.extract_entities_and_relations(query)
            
            # 扩展搜索
            enhanced_results = rag_results.copy()
            
            for entity in entities.get('entities', []):
                graph_results = await self.graph_search(entity['name'])
                for graph_item in graph_results:
                    # 检查是否已经存在
                    if not any(r.get('content', '').startswith(graph_item['entity']) for r in enhanced_results):
                        enhanced_results.append({
                            'content': f'{entity["name"]} {graph_item["relation"]} {graph_item["entity"]}: {graph_item["description"]}',
                            'metadata': {
                                'source': 'knowledge_graph',
                                'confidence': graph_item.get('weight', 0.5),
                                'relation_type': graph_item.get('relation', 'unknown')
                            },
                            'score': graph_item.get('weight', 0.5)
                        })
            
            # 按分数排序
            enhanced_results.sort(key=lambda x: x.get('score', 0), reverse=True)
            
            return enhanced_results[:10]  # 返回前10个结果
        except Exception as e:
            print(f'混合搜索失败: {str(e)}')
            return rag_results
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
        self.executor.shutdown(wait=True)

# 创建全局GraphRAG服务实例
graphrag_service = GraphRAGService()