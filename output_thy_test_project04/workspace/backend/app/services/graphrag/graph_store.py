"""
图数据库服务
使用Neo4j存储和管理知识图谱
"""
from typing import List, Dict, Optional, Any, Tuple
from neo4j import GraphDatabase
import logging
from ..core.config import settings

logger = logging.getLogger(__name__)


class GraphStore:
    """图数据库服务类"""
    
    def __init__(
        self,
        uri: str = None,
        user: str = None,
        password: str = None
    ):
        """
        初始化图数据库连接
        Args:
            uri: Neo4j URI
            user: 用户名
            password: 密码
        """
        self.uri = uri or settings.NEO4J_URI
        self.user = user or settings.NEO4J_USER
        self.password = password or settings.NEO4J_PASSWORD
        
        self.driver = None
        self._connect()
    
    def _connect(self):
        """连接到Neo4j"""
        try:
            self.driver = GraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password)
            )
            # 测试连接
            self.driver.verify_connectivity()
            logger.info(f'成功连接到Neo4j: {self.uri}')
        except Exception as e:
            logger.error(f'连接Neo4j失败: {e}')
            self.driver = None
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
            logger.info('Neo4j连接已关闭')
    
    def execute_query(
        self,
        query: str,
        parameters: Dict = None
    ) -> List[Dict]:
        """
        执行Cypher查询
        Args:
            query: Cypher查询语句
            parameters: 查询参数
        Returns:
            查询结果列表
        """
        if not self.driver:
            logger.error('Neo4j未连接')
            return []
        
        try:
            with self.driver.session() as session:
                result = session.run(query, parameters or {})
                return [record.data() for record in result]
        except Exception as e:
            logger.error(f'执行查询失败: {e}')
            return []
    
    def create_entity(
        self,
        name: str,
        entity_type: str,
        properties: Dict = None
    ) -> Optional[int]:
        """
        创建实体节点
        Args:
            name: 实体名称
            entity_type: 实体类型
            properties: 额外属性
        Returns:
            节点ID
        """
        query = '''
        MERGE (e:Entity {name: $name, type: $type})
        ON CREATE SET e.created_at = datetime()
        SET e += $properties
        RETURN id(e) as id
        '''
        
        properties = properties or {}
        properties['description'] = properties.get('description', '')
        
        try:
            with self.driver.session() as session:
                result = session.run(query, {
                    'name': name,
                    'type': entity_type,
                    'properties': properties
                })
                record = result.single()
                if record:
                    entity_id = record['id']
                    logger.info(f'创建实体: {name} (ID: {entity_id})')
                    return entity_id
        except Exception as e:
            logger.error(f'创建实体失败: {e}')
            return None
    
    def create_relation(
        self,
        source_name: str,
        target_name: str,
        relation_type: str,
        properties: Dict = None
    ) -> bool:
        """
        创建实体间的关系
        Args:
            source_name: 源实体名称
            target_name: 目标实体名称
            relation_type: 关系类型
            properties: 额外属性
        Returns:
            是否成功
        """
        query = '''
        MATCH (source:Entity {name: $source_name})
        MATCH (target:Entity {name: $target_name})
        MERGE (source)-[r:RELATION {type: $relation_type}]->(target)
        ON CREATE SET r.created_at = datetime()
        SET r += $properties
        RETURN r
        '''
        
        properties = properties or {}
        properties['description'] = properties.get('description', '')
        
        try:
            with self.driver.session() as session:
                result = session.run(query, {
                    'source_name': source_name,
                    'target_name': target_name,
                    'relation_type': relation_type,
                    'properties': properties
                })
                # 检查是否成功创建
                if result.single():
                    logger.info(f'创建关系: {source_name} -[{relation_type}]-> {target_name}')
                    return True
        except Exception as e:
            logger.error(f'创建关系失败: {e}')
            return False
    
    def find_entity(self, name: str) -> Optional[Dict]:
        """
        查找实体
        Args:
            name: 实体名称
        Returns:
            实体信息
        """
        query = '''
        MATCH (e:Entity {name: $name})
        RETURN e
        '''
        
        results = self.execute_query(query, {'name': name})
        return results[0] if results else None
    
    def find_related_entities(
        self,
        entity_name: str,
        max_depth: int = 2,
        relation_type: Optional[str] = None
    ) -> List[Dict]:
        """
        查找相关实体（图遍历）
        Args:
            entity_name: 起始实体名称
            max_depth: 最大遍历深度
            relation_type: 关系类型过滤（可选）
        Returns:
            相关实体列表
        """
        relation_filter = f':{relation_type}' if relation_type else ''
        
        query = f'''
        MATCH path = (e:Entity {{name: $entity_name}})-[*1..{max_depth}]-(related:Entity)
        RETURN DISTINCT related.name as name,
               related.type as type,
               related.description as description,
               length(path) as distance
        ORDER BY distance
        LIMIT 50
        '''
        
        return self.execute_query(query, {'entity_name': entity_name})
    
    def find_path(
        self,
        source_name: str,
        target_name: str,
        max_depth: int = 5
    ) -> List[Dict]:
        """
        查找两个实体之间的路径
        Args:
            source_name: 源实体名称
            target_name: 目标实体名称
            max_depth: 最大深度
        Returns:
            路径列表
        """
        query = f'''
        MATCH path = shortestPath(
            (source:Entity {{name: $source_name}})-[*1..{max_depth}]-(target:Entity {{name: $target_name}})
        )
        RETURN [node in nodes(path) | node.name] as path,
               [rel in relationships(path) | rel.type] as relations,
               length(path) as length
        '''
        
        return self.execute_query(query, {
            'source_name': source_name,
            'target_name': target_name
        })
    
    def get_graph_statistics(self) -> Dict:
        """
        获取图统计信息
        Returns:
            统计信息字典
        """
        query = '''
        MATCH (e:Entity)
        WITH count(e) as entity_count
        MATCH ()-[r:RELATION]->()
        RETURN entity_count, count(r) as relation_count
        '''
        
        results = self.execute_query(query)
        if results:
            return {
                'entity_count': results[0]['entity_count'],
                'relation_count': results[0]['relation_count']
            }
        return {'entity_count': 0, 'relation_count': 0}
    
    def search_entities_by_type(self, entity_type: str) -> List[Dict]:
        """
        按类型搜索实体
        Args:
            entity_type: 实体类型
        Returns:
            实体列表
        """
        query = '''
        MATCH (e:Entity {type: $entity_type})
        RETURN e.name as name, e.type as type, e.description as description
        ORDER BY e.name
        '''
        
        return self.execute_query(query, {'entity_type': entity_type})
    
    def clear_graph(self) -> bool:
        """
        清空图数据库
        Returns:
            是否成功
        """
        query = 'MATCH (n) DETACH DELETE n'
        try:
            self.execute_query(query)
            logger.warning('图数据库已清空')
            return True
        except Exception as e:
            logger.error(f'清空图数据库失败: {e}')
            return False


# 全局单例
_graph_store: Optional[GraphStore] = None


def get_graph_store() -> GraphStore:
    """获取图存储单例"""
    global _graph_store
    if _graph_store is None:
        _graph_store = GraphStore()
    return _graph_store