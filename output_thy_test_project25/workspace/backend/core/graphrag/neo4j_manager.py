from neo4j import GraphDatabase
from typing import List, Dict, Any, Optional
from loguru import logger
from config import settings
import json

class Neo4jManager:
    '''Neo4j图数据库管理器'''
    
    def __init__(self):
        '''初始化Neo4j连接'''
        self.driver = None
        self._connect()
    
    def _connect(self):
        '''连接到Neo4j数据库'''
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            # 测试连接
            self.driver.verify_connectivity()
            logger.info('成功连接到Neo4j数据库')
        except Exception as e:
            logger.warning(f'连接Neo4j失败: {str(e)}')
            logger.info('将使用内存图数据库替代')
            self.driver = None
    
    def close(self):
        '''关闭连接'''
        if self.driver:
            self.driver.close()
    
    def execute_query(
        self, 
        query: str, 
        parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        '''执行Cypher查询
        
        Args:
            query: Cypher查询语句
            parameters: 查询参数
            
        Returns:
            查询结果列表
        '''
        if not self.driver:
            logger.warning('Neo4j未连接，返回空结果')
            return []
        
        try:
            with self.driver.session() as session:
                result = session.run(query, parameters or {})
                return [record.data() for record in result]
        except Exception as e:
            logger.error(f'执行查询失败: {str(e)}')
            return []
    
    async def create_entity(
        self, 
        entity_type: str, 
        name: str, 
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        '''创建实体节点
        
        Args:
            entity_type: 实体类型
            name: 实体名称
            properties: 额外属性
            
        Returns:
            是否创建成功
        '''
        query = f'''
        MERGE (e:{entity_type} {{name: $name}})
        SET e += $properties
        RETURN e
        '''
        
        props = properties or {}
        props['name'] = name
        
        try:
            results = self.execute_query(query, {'name': name, 'properties': props})
            return len(results) > 0
        except Exception as e:
            logger.error(f'创建实体失败: {str(e)}')
            return False
    
    async def create_relationship(
        self, 
        from_entity: tuple[str, str],  # (type, name)
        to_entity: tuple[str, str],    # (type, name)
        relation_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        '''创建实体间的关系
        
        Args:
            from_entity: 起始实体 (类型, 名称)
            to_entity: 目标实体 (类型, 名称)
            relation_type: 关系类型
            properties: 关系属性
            
        Returns:
            是否创建成功
        '''
        query = f'''
        MATCH (a:{from_entity[0]} {{name: $from_name}})
        MATCH (b:{to_entity[0]} {{name: $to_name}})
        MERGE (a)-[r:{relation_type}]->(b)
        SET r += $properties
        RETURN r
        '''
        
        try:
            results = self.execute_query(query, {
                'from_name': from_entity[1],
                'to_name': to_entity[1],
                'properties': properties or {}
            })
            return len(results) > 0
        except Exception as e:
            logger.error(f'创建关系失败: {str(e)}')
            return False
    
    async def find_related_entities(
        self, 
        entity_type: str, 
        entity_name: str,
        max_depth: int = 2
    ) -> List[Dict[str, Any]]:
        '''查找相关实体
        
        Args:
            entity_type: 实体类型
            entity_name: 实体名称
            max_depth: 最大深度
            
        Returns:
            相关实体列表
        '''
        query = f'''
        MATCH (e:{entity_type} {{name: $name}})-[r*1..{max_depth}]-(related)
        RETURN DISTINCT related, r
        LIMIT 50
        '''
        
        try:
            results = self.execute_query(query, {'name': entity_name})
            logger.info(f'找到 {len(results)} 个相关实体')
            return results
        except Exception as e:
            logger.error(f'查找相关实体失败: {str(e)}')
            return []
    
    async def search_path(
        self, 
        from_entity: tuple[str, str],
        to_entity: tuple[str, str],
        max_depth: int = 4
    ) -> List[Dict[str, Any]]:
        '''查找两个实体间的路径
        
        Args:
            from_entity: 起始实体 (类型, 名称)
            to_entity: 目标实体 (类型, 名称)
            max_depth: 最大深度
            
        Returns:
            路径列表
        '''
        query = f'''
        MATCH path = shortestPath(
            (a:{from_entity[0]} {{name: $from_name}})-[*1..{max_depth}]-(b:{to_entity[0]} {{name: $to_name}})
        )
        RETURN path
        LIMIT 10
        '''
        
        try:
            results = self.execute_query(query, {
                'from_name': from_entity[1],
                'to_name': to_entity[1]
            })
            logger.info(f'找到 {len(results)} 条路径')
            return results
        except Exception as e:
            logger.error(f'查找路径失败: {str(e)}')
            return []

# 创建全局实例
neo4j_manager = Neo4jManager()