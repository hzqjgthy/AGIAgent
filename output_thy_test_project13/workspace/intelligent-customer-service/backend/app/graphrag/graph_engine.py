"""
GraphRAG（图增强生成）引擎实现
提供知识图谱构建、查询和推理能力
"""

from typing import List, Dict, Any, Optional, Set, Tuple
import logging
from datetime import datetime
import networkx as nx
from neo4j import GraphDatabase
import json

from app.core.config import settings
from app.models.models import GraphEntity, GraphRelation
from app.models.schemas import (
    GraphQueryRequest, GraphQueryResponse,
    GraphEntityResponse, GraphRelationResponse
)

logger = logging.getLogger(__name__)


class GraphRAGEngine:
    """GraphRAG引擎类"""
    
    def __init__(self):
        """初始化GraphRAG引擎"""
        self.driver = None
        self.nx_graph = nx.DiGraph()
        self.is_initialized = False
        
    async def initialize(self):
        """初始化GraphRAG引擎"""
        try:
            logger.info("正在初始化GraphRAG引擎...")
            
            # 连接Neo4j
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            
            # 验证连接
            self.driver.verify_connectivity()
            logger.info(f"已连接到Neo4j: {settings.NEO4J_URI}")
            
            # 创建索引和约束
            await self._setup_database()
            
            self.is_initialized = True
            logger.info("GraphRAG引擎初始化成功")
            
        except Exception as e:
            logger.error(f"GraphRAG引擎初始化失败: {str(e)}", exc_info=True)
            raise
    
    async def _setup_database(self):
        """设置数据库索引和约束"""
        try:
            with self.driver.session() as session:
                # 创建唯一约束
                queries = [
                    "CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE",
                    "CREATE INDEX entity_name IF NOT EXISTS FOR (e:Entity) ON (e.name)",
                    "CREATE INDEX entity_type IF NOT EXISTS FOR (e:Entity) ON (e.type)",
                    "CREATE INDEX relation_type IF NOT EXISTS FOR ()-[r:RELATED]-() ON (r.type)"
                ]
                
                for query in queries:
                    try:
                        session.run(query)
                    except Exception as e:
                        if "already exists" not in str(e):
                            logger.warning(f"创建索引/约束时出现警告: {str(e)}")
                
                logger.info("Neo4j索引和约束设置完成")
                
        except Exception as e:
            logger.error(f"设置数据库失败: {str(e)}", exc_info=True)
            raise
    
    async def create_entity(
        self,
        kb_id: str,
        name: str,
        entity_type: Optional[str] = None,
        description: Optional[str] = None,
        properties: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        创建图实体
        
        Args:
            kb_id: 知识库ID
            name: 实体名称
            entity_type: 实体类型
            description: 实体描述
            properties: 实体属性
            
        Returns:
            实体ID
        """
        try:
            with self.driver.session() as session:
                query = """
                CREATE (e:Entity {
                    id: randomUUID(),
                    kb_id: $kb_id,
                    name: $name,
                    type: $entity_type,
                    description: $description,
                    properties: $properties,
                    created_at: datetime()
                })
                RETURN e.id as id
                """
                
                result = session.run(
                    query,
                    kb_id=kb_id,
                    name=name,
                    entity_type=entity_type,
                    description=description,
                    properties=json.dumps(properties or {})
                )
                
                record = result.single()
                entity_id = record["id"]
                
                logger.info(f"创建实体: {name} (ID: {entity_id})")
                return entity_id
                
        except Exception as e:
            logger.error(f"创建实体失败: {str(e)}", exc_info=True)
            raise
    
    async def create_relation(
        self,
        kb_id: str,
        source_id: str,
        target_id: str,
        relation_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        创建图关系
        
        Args:
            kb_id: 知识库ID
            source_id: 源实体ID
            target_id: 目标实体ID
            relation_type: 关系类型
            properties: 关系属性
            
        Returns:
            关系ID
        """
        try:
            with self.driver.session() as session:
                query = """
                MATCH (source:Entity {id: $source_id})
                MATCH (target:Entity {id: $target_id})
                CREATE (source)-[r:RELATED {
                    id: randomUUID(),
                    kb_id: $kb_id,
                    type: $relation_type,
                    properties: $properties,
                    created_at: datetime()
                }]->(target)
                RETURN r.id as id
                """
                
                result = session.run(
                    query,
                    kb_id=kb_id,
                    source_id=source_id,
                    target_id=target_id,
                    relation_type=relation_type,
                    properties=json.dumps(properties or {})
                )
                
                record = result.single()
                relation_id = record["id"]
                
                logger.info(f"创建关系: {source_id} -[{relation_type}]-> {target_id}")
                return relation_id
                
        except Exception as e:
            logger.error(f"创建关系失败: {str(e)}", exc_info=True)
            raise
    
    async def extract_entities_and_relations(
        self,
        text: str,
        kb_id: str
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        从文本中提取实体和关系（简化版）
        
        Args:
            text: 输入文本
            kb_id: 知识库ID
            
        Returns:
            (实体列表, 关系列表)
        """
        try:
            # 这里是一个简化的实体和关系提取实现
            # 在生产环境中，应该使用NER和RE模型
            
            entities = []
            relations = []
            
            # 简单示例：提取关键词作为实体
            # 实际应该使用spaCy或其他NLP工具
            keywords = text.split()
            
            for i, keyword in enumerate(set(keywords)):
                if len(keyword) > 2:  # 过滤短词
                    entities.append({
                        "name": keyword,
                        "type": "KEYWORD",
                        "description": f"从文本中提取的关键词"
                    })
            
            # 创建一些示例关系
            if len(entities) > 1:
                relations.append({
                    "source": entities[0]["name"],
                    "target": entities[1]["name"],
                    "type": "RELATED_TO"
                })
            
            logger.info(f"从文本中提取了 {len(entities)} 个实体和 {len(relations)} 个关系")
            return entities, relations
            
        except Exception as e:
            logger.error(f"提取实体和关系失败: {str(e)}", exc_info=True)
            return [], []
    
    async def build_knowledge_graph(
        self,
        documents: List[str],
        kb_id: str
    ) -> Dict[str, int]:
        """
        从文档构建知识图谱
        
        Args:
            documents: 文档内容列表
            kb_id: 知识库ID
            
        Returns:
            统计信息
        """
        try:
            entity_count = 0
            relation_count = 0
            entity_map = {}  # 名称 -> ID映射
            
            for doc_text in documents:
                # 提取实体和关系
                entities, relations = await self.extract_entities_and_relations(
                    doc_text, kb_id
                )
                
                # 创建实体
                for entity in entities:
                    if entity["name"] not in entity_map:
                        entity_id = await self.create_entity(
                            kb_id=kb_id,
                            name=entity["name"],
                            entity_type=entity.get("type"),
                            description=entity.get("description")
                        )
                        entity_map[entity["name"]] = entity_id
                        entity_count += 1
                
                # 创建关系
                for relation in relations:
                    if relation["source"] in entity_map and relation["target"] in entity_map:
                        await self.create_relation(
                            kb_id=kb_id,
                            source_id=entity_map[relation["source"]],
                            target_id=entity_map[relation["target"]],
                            relation_type=relation["type"]
                        )
                        relation_count += 1
            
            logger.info(f"知识图谱构建完成: {entity_count} 个实体, {relation_count} 个关系")
            return {
                "entities": entity_count,
                "relations": relation_count
            }
            
        except Exception as e:
            logger.error(f"构建知识图谱失败: {str(e)}", exc_info=True)
            raise
    
    async def query_graph(
        self,
        query_text: str,
        kb_id: str,
        max_depth: int = 3
    ) -> GraphQueryResponse:
        """
        查询知识图谱
        
        Args:
            query_text: 查询文本
            kb_id: 知识库ID
            max_depth: 最大遍历深度
            
        Returns:
            图查询响应
        """
        try:
            # 从查询中提取关键词
            keywords = query_text.split()
            
            with self.driver.session() as session:
                # 查找相关实体
                entities_query = """
                MATCH (e:Entity)
                WHERE e.kb_id = $kb_id
                AND ANY(keyword IN $keywords WHERE e.name CONTAINS keyword)
                RETURN e
                LIMIT 20
                """
                
                result = session.run(
                    entities_query,
                    kb_id=kb_id,
                    keywords=keywords
                )
                
                entities = []
                entity_ids = []
                for record in result:
                    entity = record["e"]
                    entities.append({
                        "id": entity["id"],
                        "name": entity["name"],
                        "type": entity.get("type"),
                        "description": entity.get("description"),
                        "properties": json.loads(entity.get("properties", "{}"))
                    })
                    entity_ids.append(entity["id"])
                
                # 查找关系
                relations_query = """
                MATCH (e1:Entity)-[r:RELATED]->(e2:Entity)
                WHERE e1.kb_id = $kb_id
                AND e1.id IN $entity_ids
                RETURN e1, r, e2
                LIMIT 50
                """
                
                result = session.run(
                    relations_query,
                    kb_id=kb_id,
                    entity_ids=entity_ids
                )
                
                relations = []
                for record in result:
                    relations.append({
                        "source_entity_id": record["e1"]["id"],
                        "target_entity_id": record["e2"]["id"],
                        "type": record["r"]["type"],
                        "properties": json.loads(record["r"].get("properties", "{}"))
                    })
                
                # 查找路径
                paths = []
                if len(entity_ids) >= 2:
                    for i in range(min(3, len(entity_ids) - 1)):
                        path_query = """
                        MATCH path = shortestPath(
                            (e1:Entity {id: $start_id})-[:RELATED*1..{max_depth}]-(e2:Entity {id: $end_id})
                        )
                        WHERE e1.kb_id = $kb_id AND e2.kb_id = $kb_id
                        RETURN path
                        LIMIT 5
                        """
                        
                        result = session.run(
                            path_query,
                            kb_id=kb_id,
                            start_id=entity_ids[i],
                            end_id=entity_ids[i + 1],
                            max_depth=max_depth
                        )
                        
                        for record in result:
                            path = record["path"]
                            path_data = []
                            for node in path.nodes:
                                path_data.append({
                                    "type": "entity",
                                    "name": node["name"],
                                    "entity_type": node.get("type")
                                })
                            paths.append(path_data)
                
                return GraphQueryResponse(
                    entities=[GraphEntityResponse(**e) for e in entities],
                    relations=[GraphRelationResponse(**r) for r in relations],
                    paths=paths
                )
                
        except Exception as e:
            logger.error(f"查询知识图谱失败: {str(e)}", exc_info=True)
            raise
    
    async def get_subgraph(
        self,
        entity_name: str,
        kb_id: str,
        depth: int = 2
    ) -> Dict[str, Any]:
        """
        获取实体的子图
        
        Args:
            entity_name: 实体名称
            kb_id: 知识库ID
            depth: 遍历深度
            
        Returns:
            子图数据
        """
        try:
            with self.driver.session() as session:
                query = f"""
                MATCH path = (e:Entity {{name: $name, kb_id: $kb_id}})-[r:RELATED*1..{depth}]-(related:Entity)
                RETURN path, e, r, related
                LIMIT 100
                """
                
                result = session.run(query, name=entity_name, kb_id=kb_id)
                
                nodes = {}
                edges = []
                
                for record in result:
                    # 添加节点
                    start_node = record["e"]
                    end_node = record["related"]
                    
                    if start_node["id"] not in nodes:
                        nodes[start_node["id"]] = {
                            "id": start_node["id"],
                            "name": start_node["name"],
                            "type": start_node.get("type"),
                            "description": start_node.get("description")
                        }
                    
                    if end_node["id"] not in nodes:
                        nodes[end_node["id"]] = {
                            "id": end_node["id"],
                            "name": end_node["name"],
                            "type": end_node.get("type"),
                            "description": end_node.get("description")
                        }
                    
                    # 添加边
                    for rel in record["r"]:
                        edges.append({
                            "source": rel.start_node["id"],
                            "target": rel.end_node["id"],
                            "type": rel["type"]
                        })
                
                return {
                    "nodes": list(nodes.values()),
                    "edges": edges
                }
                
        except Exception as e:
            logger.error(f"获取子图失败: {str(e)}", exc_info=True)
            raise
    
    async def graph_enhanced_search(
        self,
        query: str,
        kb_id: str,
        max_results: int = 10
    ) -> List[Dict[str, Any]]:
        """
        图增强搜索
        
        Args:
            query: 查询文本
            kb_id: 知识库ID
            max_results: 最大结果数
            
        Returns:
            搜索结果
        """
        try:
            # 1. 查询知识图谱获取相关实体
            graph_result = await self.query_graph(query, kb_id)
            
            # 2. 提取实体信息
            results = []
            for entity in graph_result.entities:
                results.append({
                    "type": "entity",
                    "name": entity.name,
                    "entity_type": entity.entity_type,
                    "description": entity.description,
                    "relevance": 0.8  # 简化的相关性评分
                })
            
            # 3. 提取关系信息
            for relation in graph_result.relations:
                results.append({
                    "type": "relation",
                    "relation_type": relation.relation_type,
                    "properties": relation.properties,
                    "relevance": 0.7
                })
            
            # 4. 按相关性排序并限制结果数量
            results.sort(key=lambda x: x["relevance"], reverse=True)
            return results[:max_results]
            
        except Exception as e:
            logger.error(f"图增强搜索失败: {str(e)}", exc_info=True)
            return []
    
    async def close(self):
        """关闭GraphRAG引擎"""
        try:
            if self.driver:
                self.driver.close()
                logger.info("Neo4j连接已关闭")
        except Exception as e:
            logger.error(f"关闭GraphRAG引擎失败: {str(e)}", exc_info=True)