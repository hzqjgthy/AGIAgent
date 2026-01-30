"""
GraphRAG（图检索增强生成）服务实现
使用Neo4j图数据库构建和检索知识图谱
"""
import logging
from typing import List, Dict, Any, Optional
from neo4j import GraphDatabase
import json

from app.core.config import settings

logger = logging.getLogger(__name__)

class GraphRAGService:
    """GraphRAG服务类"""
    
    def __init__(self):
        """初始化GraphRAG服务"""
        self.driver = None
        self._init_neo4j()
    
    def _init_neo4j(self):
        """初始化Neo4j连接"""
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            # 测试连接
            with self.driver.session() as session:
                session.run('RETURN 1')
            logger.info('✅ Neo4j连接成功')
        except Exception as e:
            logger.error(f'❌ Neo4j连接失败: {str(e)}')
            self.driver = None
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
            logger.info('Neo4j连接已关闭')
    
    def create_entity(self, entity_data: Dict[str, Any]) -> Optional[int]:
        """
        创建实体节点
        
        Args:
            entity_data: 实体数据 {name, type, description, properties}
            
        Returns:
            节点ID
        """
        if not self.driver:
            logger.warning('Neo4j未连接')
            return None
            
        try:
            with self.driver.session() as session:
                query = '''
                CREATE (e:Entity {
                    name: $name,
                    type: $type,
                    description: $description,
                    properties: $properties,
                    created_at: datetime()
                })
                RETURN id(e) as id
                '''
                result = session.run(
                    query,
                    name=entity_data.get('name', ''),
                    type=entity_data.get('type', 'default'),
                    description=entity_data.get('description', ''),
                    properties=json.dumps(entity_data.get('properties', {}))
                )
                record = result.single()
                if record:
                    entity_id = record['id']
                    logger.info(f'✅ 创建实体: {entity_data.get("name")} (ID: {entity_id})')
                    return entity_id
        except Exception as e:
            logger.error(f'❌ 创建实体失败: {str(e)}')
        return None
    
    def create_relationship(
        self, 
        source_name: str, 
        target_name: str, 
        rel_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        创建关系
        
        Args:
            source_name: 源实体名称
            target_name: 目标实体名称
            rel_type: 关系类型
            properties: 关系属性
            
        Returns:
            是否成功
        """
        if not self.driver:
            logger.warning('Neo4j未连接')
            return False
            
        try:
            with self.driver.session() as session:
                query = '''
                MATCH (source:Entity {name: $source_name})
                MATCH (target:Entity {name: $target_name})
                CREATE (source)-[r:RELATIONSHIP {
                    type: $rel_type,
                    properties: $properties,
                    created_at: datetime()
                }]->(target)
                RETURN r
                '''
                session.run(
                    query,
                    source_name=source_name,
                    target_name=target_name,
                    rel_type=rel_type,
                    properties=json.dumps(properties or {})
                )
                logger.info(f'✅ 创建关系: {source_name} -{rel_type}-> {target_name}')
                return True
        except Exception as e:
            logger.error(f'❌ 创建关系失败: {str(e)}')
        return False
    
    def graph_search(
        self, 
        query: str, 
        max_depth: int = 2,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        图搜索：查找与查询相关的实体和关系
        
        Args:
            query: 查询文本
            max_depth: 最大遍历深度
            limit: 返回结果数量限制
            
        Returns:
            搜索结果列表
        """
        if not self.driver:
            logger.warning('Neo4j未连接')
            return []
            
        try:
            with self.driver.session() as session:
                # 全文搜索匹配实体
                search_query = '''
                MATCH (e:Entity)
                WHERE e.name CONTAINS $query OR e.description CONTAINS $query
                OPTIONAL MATCH (e)-[r:RELATIONSHIP]-(related:Entity)
                RETURN e, collect({
                    relationship: r.type,
                    entity: related.name,
                    entity_type: related.type
                }) as related_entities
                LIMIT $limit
                '''
                result = session.run(
                    search_query,
                    query=query,
                    limit=limit
                )
                
                formatted_results = []
                for record in result:
                    entity = record['e']
                    formatted_results.append({
                        'name': entity['name'],
                        'type': entity['type'],
                        'description': entity.get('description', ''),
                        'properties': json.loads(entity.get('properties', '{}')),
                        'related_entities': record['related_entities']
                    })
                
                logger.info(f'🔍 图搜索找到 {len(formatted_results)} 个相关实体')
                return formatted_results
                
        except Exception as e:
            logger.error(f'❌ 图搜索失败: {str(e)}')
            return []
    
    def get_entity_context(self, entity_name: str) -> Dict[str, Any]:
        """
        获取实体的完整上下文（包括所有关系）
        
        Args:
            entity_name: 实体名称
            
        Returns:
            实体上下文信息
        """
        if not self.driver:
            logger.warning('Neo4j未连接')
            return {}
            
        try:
            with self.driver.session() as session:
                query = '''
                MATCH (e:Entity {name: $entity_name})
                OPTIONAL MATCH (e)-[r_out:RELATIONSHIP]->(target:Entity)
                OPTIONAL MATCH (source:Entity)-[r_in:RELATIONSHIP]->(e)
                RETURN e,
                       collect(DISTINCT {type: r_out.type, target: target.name}) as outgoing,
                       collect(DISTINCT {type: r_in.type, source: source.name}) as incoming
                '''
                result = session.run(query, entity_name=entity_name)
                record = result.single()
                
                if record:
                    entity = record['e']
                    return {
                        'name': entity['name'],
                        'type': entity['type'],
                        'description': entity.get('description', ''),
                        'properties': json.loads(entity.get('properties', '{}')),
                        'outgoing_relationships': [r for r in record['outgoing'] if r['target']],
                        'incoming_relationships': [r for r in record['incoming'] if r['source']]
                    }
        except Exception as e:
            logger.error(f'❌ 获取实体上下文失败: {str(e)}')
        return {}
    
    def build_knowledge_graph_from_text(self, text: str) -> bool:
        """
        从文本构建知识图谱（简化版）
        
        Args:
            text: 输入文本
            
        Returns:
            是否成功
        """
        if not self.driver:
            logger.warning('Neo4j未连接')
            return False
            
        try:
            # 这里应该使用NLP提取实体和关系
            # 简化示例：提取关键术语并创建简单的图谱
            import re
            
            # 提取可能的关键词（简化版）
            words = re.findall(r'\b[A-Z][a-z]+\b', text)
            unique_words = list(set(words))[:10]  # 限制数量
            
            # 创建实体
            for i, word in enumerate(unique_words):
                self.create_entity({
                    'name': word,
                    'type': 'keyword',
                    'description': f'从文本中提取的关键词',
                    'properties': {'index': i}
                })
            
            # 创建简单的关系链
            for i in range(len(unique_words) - 1):
                self.create_relationship(
                    unique_words[i],
                    unique_words[i + 1],
                    'related_to',
                    {'confidence': 0.8}
                )
            
            logger.info(f'✅ 从文本构建知识图谱成功，提取了 {len(unique_words)} 个实体')
            return True
            
        except Exception as e:
            logger.error(f'❌ 构建知识图谱失败: {str(e)}')
        return False
    
    def get_graph_stats(self) -> Dict[str, Any]:
        """获取图数据库统计信息"""
        if not self.driver:
            return {'status': 'disconnected'}
            
        try:
            with self.driver.session() as session:
                # 统计节点数
                node_count = session.run('MATCH (n) RETURN count(n) as count').single()['count']
                
                # 统计关系数
                rel_count = session.run('MATCH ()-[r]->() RETURN count(r) as count').single()['count']
                
                return {
                    'status': 'connected',
                    'node_count': node_count,
                    'relationship_count': rel_count
                }
        except Exception as e:
            logger.error(f'❌ 获取图统计失败: {str(e)}')
            return {'status': 'error', 'error': str(e)}
    
    def clear_graph(self) -> bool:
        """清空图数据库"""
        if not self.driver:
            return False
            
        try:
            with self.driver.session() as session:
                session.run('MATCH (n) DETACH DELETE n')
                logger.info('✅ 图数据库已清空')
                return True
        except Exception as e:
            logger.error(f'❌ 清空图数据库失败: {str(e)}')
            return False

# 全局GraphRAG服务实例
graphrag_service = GraphRAGService()