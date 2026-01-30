"""
GraphRAG (Graph-based Retrieval-Augmented Generation) 服务
实现知识图谱构建、实体关系抽取和图检索
"""

from typing import List, Dict, Any, Optional, Tuple
from neo4j import GraphDatabase
from app.core.config import settings
from loguru import logger
import json


class GraphRAGService:
    """GraphRAG服务类"""
    
    def __init__(self):
        """初始化GraphRAG服务"""
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        self._initialize_constraints()
        logger.info('GraphRAG服务初始化完成')
    
    def close(self):
        """关闭数据库连接"""
        self.driver.close()
    
    def _initialize_constraints(self):
        """初始化数据库约束"""
        with self.driver.session() as session:
            # 创建唯一性约束
            try:
                session.run('CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE')
                logger.info('成功创建实体名称唯一约束')
            except Exception as e:
                logger.warning(f'创建约束失败（可能已存在）: {str(e)}')
    
    def _extract_entities_and_relations(self, text: str) -> Tuple[List[Dict], List[Dict]]:
        """
        从文本中抽取实体和关系
        在实际应用中，这里应该使用NER模型和关系抽取模型
        这里提供一个简化的示例实现
        
        Args:
            text: 输入文本
            
        Returns:
            (实体列表, 关系列表)
        """
        entities = []
        relations = []
        
        # 简化的实体抽取规则（实际应该使用LLM或NER模型）
        # 这里只是示例，实际项目中应该使用更sophisticated的方法
        
        # 常见实体类型
        entity_patterns = {
            '技术': ['Python', 'Java', 'JavaScript', 'React', 'FastAPI', 'Docker', 'Kubernetes'],
            '概念': ['RAG', 'LLM', '向量数据库', '知识图谱', '微服务'],
            '工具': ['Git', 'VSCode', 'Postman', 'Docker Compose']
        }
        
        # 抽取实体
        for entity_type, keywords in entity_patterns.items():
            for keyword in keywords:
                if keyword in text:
                    entities.append({
                        'name': keyword,
                        'type': entity_type,
                        'description': f'{entity_type}: {keyword}'
                    })
        
        # 简化的关系抽取
        if '使用' in text or '包含' in text:
            for i in range(len(entities) - 1):
                relations.append({
                    'source': entities[i]['name'],
                    'target': entities[i + 1]['name'],
                    'type': 'RELATED_TO',
                    'properties': {'confidence': 0.8}
                })
        
        return entities, relations
    
    def create_entity(
        self,
        name: str,
        entity_type: str,
        description: Optional[str] = None,
        properties: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        创建实体节点
        
        Args:
            name: 实体名称
            entity_type: 实体类型
            description: 实体描述
            properties: 额外属性
            
        Returns:
            创建的实体信息
        """
        with self.driver.session() as session:
            query = '''
            MERGE (e:Entity {name: $name})
            SET e.type = $type,
                e.description = $description,
                e.properties = $properties,
                e.updated_at = datetime()
            RETURN e
            '''
            result = session.run(
                query,
                name=name,
                type=entity_type,
                description=description,
                properties=properties or {}
            )
            record = result.single()
            return dict(record['e'])
    
    def create_relation(
        self,
        source_name: str,
        target_name: str,
        relation_type: str,
        properties: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        创建实体间的关系
        
        Args:
            source_name: 源实体名称
            target_name: 目标实体名称
            relation_type: 关系类型
            properties: 关系属性
            
        Returns:
            创建的关系信息
        """
        with self.driver.session() as session:
            query = '''
            MATCH (source:Entity {name: $source_name})
            MATCH (target:Entity {name: $target_name})
            MERGE (source)-[r:RELATION {type: $relation_type}]->(target)
            SET r.properties = $properties,
                r.weight = COALESCE(r.weight, 1.0),
                r.updated_at = datetime()
            RETURN r
            '''
            result = session.run(
                query,
                source_name=source_name,
                target_name=target_name,
                relation_type=relation_type,
                properties=properties or {}
            )
            record = result.single()
            return dict(record['r']) if record else {}
    
    def build_graph_from_text(self, text: str, doc_id: str) -> Dict[str, Any]:
        """
        从文本构建知识图谱
        
        Args:
            text: 输入文本
            doc_id: 文档ID
            
        Returns:
            构建结果统计
        """
        try:
            # 抽取实体和关系
            entities, relations = self._extract_entities_and_relations(text)
            
            created_entities = []
            created_relations = []
            
            # 创建实体
            for entity in entities:
                try:
                    result = self.create_entity(
                        name=entity['name'],
                        entity_type=entity['type'],
                        description=entity.get('description')
                    )
                    created_entities.append(result)
                except Exception as e:
                    logger.warning(f'创建实体失败 {entity["name"]}: {str(e)}')
            
            # 创建关系
            for relation in relations:
                try:
                    result = self.create_relation(
                        source_name=relation['source'],
                        target_name=relation['target'],
                        relation_type=relation['type'],
                        properties=relation.get('properties')
                    )
                    if result:
                        created_relations.append(result)
                except Exception as e:
                    logger.warning(f'创建关系失败: {str(e)}')
            
            logger.info(f'从文档 {doc_id} 构建图谱: {len(created_entities)} 个实体, {len(created_relations)} 个关系')
            
            return {
                'entities_created': len(created_entities),
                'relations_created': len(created_relations),
                'doc_id': doc_id
            }
            
        except Exception as e:
            logger.error(f'构建知识图谱失败: {str(e)}')
            raise
    
    def search_by_entity(self, entity_name: str, depth: int = 2) -> List[Dict[str, Any]]:
        """
        基于实体的图检索
        
        Args:
            entity_name: 实体名称
            depth: 检索深度
            
        Returns:
            检索结果列表
        """
        with self.driver.session() as session:
            query = '''
            MATCH (start:Entity {name: $entity_name})
            CALL apoc.path.subgraphAll(start, {
                maxLevel: $depth,
                relationshipFilter: 'RELATION>'
            })
            YIELD nodes, relationships
            RETURN nodes, relationships
            LIMIT 100
            '''
            # 如果没有apoc，使用标准Cypher
            query = f'''
            MATCH path = (start:Entity {{name: $entity_name}})-[*1..{depth}]-(related)
            RETURN path,
                   related.name as name,
                   related.type as type,
                   related.description as description
            ORDER BY length(path)
            LIMIT 50
            '''
            
            result = session.run(query, entity_name=entity_name)
            records = result.data()
            
            logger.info(f'基于实体 {entity_name} 检索到 {len(records)} 个相关节点')
            return records
    
    def semantic_search(
        self,
        query: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        语义搜索（基于关键词匹配）
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            搜索结果列表
        """
        with self.driver.session() as session:
            # 全文搜索
            query_cypher = '''
            CALL db.index.fulltext.queryNodes('entitySearch', $query)
            YIELD node, score
            RETURN node.name as name, node.type as type, node.description as description, score
            ORDER BY score DESC
            LIMIT $top_k
            '''
            
            # 如果没有全文索引，使用模糊匹配
            query_cypher = f'''
            MATCH (e:Entity)
            WHERE e.name CONTAINS $query OR e.description CONTAINS $query
            RETURN e.name as name, e.type as type, e.description as description, 1.0 as score
            ORDER BY e.name
            LIMIT {top_k}
            '''
            
            result = session.run(query, query=query, top_k=top_k)
            records = result.data()
            
            logger.info(f'语义搜索 "{query}" 返回 {len(records)} 个结果')
            return records
    
    def get_entity_neighbors(
        self,
        entity_name: str,
        relation_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取实体的邻居节点
        
        Args:
            entity_name: 实体名称
            relation_type: 关系类型过滤（可选）
            
        Returns:
            邻居节点列表
        """
        with self.driver.session() as session:
            if relation_type:
                query = '''
                MATCH (e:Entity {name: $entity_name})-[r:RELATION {type: $relation_type}]-(neighbor)
                RETURN neighbor.name as name,
                       neighbor.type as type,
                       neighbor.description as description,
                       r.type as relation_type
                '''
                result = session.run(query, entity_name=entity_name, relation_type=relation_type)
            else:
                query = '''
                MATCH (e:Entity {name: $entity_name})-[r:RELATION]-(neighbor)
                RETURN neighbor.name as name,
                       neighbor.type as type,
                       neighbor.description as description,
                       r.type as relation_type
                '''
                result = session.run(query, entity_name=entity_name)
            
            records = result.data()
            return records
    
    def get_graph_stats(self) -> Dict[str, Any]:
        """
        获取图谱统计信息
        
        Returns:
            统计信息字典
        """
        with self.driver.session() as session:
            # 统计节点数
            node_count = session.run('MATCH (n:Entity) RETURN count(n) as count').single()['count']
            
            # 统计关系数
            rel_count = session.run('MATCH ()-[r:RELATION]->() RETURN count(r) as count').single()['count']
            
            # 统计实体类型
            entity_types = session.run('''
                MATCH (e:Entity)
                RETURN e.type as type, count(e) as count
                ORDER BY count DESC
            ''').data()
            
            return {
                'total_entities': node_count,
                'total_relations': rel_count,
                'entity_types': entity_types
            }
    
    def visualize_subgraph(
        self,
        entity_name: str,
        depth: int = 2
    ) -> Dict[str, Any]:
        """
        获取子图用于可视化
        
        Args:
            entity_name: 中心实体名称
            depth: 子图深度
            
        Returns:
            包含节点和边的图数据
        """
        with self.driver.session() as session:
            query = f'''
            MATCH path = (start:Entity {{name: $entity_name}})-[*1..{depth}]-(related)
            WITH collect(DISTINCT start) + collect(DISTINCT related) as nodes,
                 collect(DISTINCT relationships(path)) as rels
            UNWIND nodes as n
            UNWIND rels as r_list
            UNWIND r_list as r
            RETURN DISTINCT
                collect(DISTINCT {{name: n.name, type: n.type, description: n.description}}) as nodes,
                collect(DISTINCT {{source: startNode(r).name, target: endNode(r).name, type: r.type}}) as edges
            '''
            
            result = session.run(query, entity_name=entity_name)
            record = result.single()
            
            if record:
                return {
                    'nodes': record['nodes'],
                    'edges': record['edges']
                }
            return {'nodes': [], 'edges': []}
    
    def delete_entity(self, entity_name: str) -> bool:
        """
        删除实体及其所有关系
        
        Args:
            entity_name: 实体名称
            
        Returns:
            是否删除成功
        """
        with self.driver.session() as session:
            query = '''
            MATCH (e:Entity {name: $entity_name})
            DETACH DELETE e
            RETURN count(*) as deleted
            '''
            result = session.run(query, entity_name=entity_name)
            count = result.single()['deleted']
            logger.info(f'删除实体 {entity_name} 及其 {count} 个关系')
            return count > 0
    
    def clear_all(self) -> bool:
        """
        清空所有图谱数据
        
        Returns:
            是否清空成功
        """
        with self.driver.session() as session:
            session.run('MATCH (n) DETACH DELETE n')
            logger.info('已清空所有图谱数据')
            return True


# 全局GraphRAG服务实例
graphrag_service = GraphRAGService()