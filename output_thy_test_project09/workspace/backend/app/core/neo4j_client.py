"""
Neo4j图数据库连接管理
"""
from neo4j import AsyncGraphDatabase, AsyncDriver
from typing import Optional, List, Dict, Any
from .config import settings
import logging

logger = logging.getLogger(__name__)


class Neo4jClient:
    """Neo4j客户端类"""
    
    def __init__(self):
        self.driver: Optional[AsyncDriver] = None
        self._uri = settings.NEO4J_URI
        self._user = settings.NEO4J_USER
        self._password = settings.NEO4J_PASSWORD
    
    async def connect(self) -> None:
        """连接到Neo4j数据库"""
        try:
            self.driver = AsyncGraphDatabase.driver(
                self._uri,
                auth=(self._user, self._password)
            )
            # 验证连接
            await self.driver.verify_connectivity()
            logger.info("成功连接到Neo4j数据库")
        except Exception as e:
            logger.error(f"连接Neo4j失败: {str(e)}")
            raise
    
    async def close(self) -> None:
        """关闭数据库连接"""
        if self.driver:
            await self.driver.close()
            logger.info("Neo4j连接已关闭")
    
    async def execute_query(
        self,
        query: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        执行Cypher查询
        
        Args:
            query: Cypher查询语句
            parameters: 查询参数
            
        Returns:
            查询结果列表
        """
        if not self.driver:
            await self.connect()
        
        try:
            async with self.driver.session() as session:
                result = await session.run(query, parameters or {})
                records = await result.data()
                return records
        except Exception as e:
            logger.error(f"执行查询失败: {str(e)}")
            raise
    
    async def create_node(
        self,
        label: str,
        properties: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        创建节点
        
        Args:
            label: 节点标签
            properties: 节点属性
            
        Returns:
            创建的节点信息
        """
        query = f"""
        CREATE (n:{label} $properties)
        RETURN n
        """
        result = await self.execute_query(query, {"properties": properties})
        return result[0]["n"] if result else None
    
    async def create_relationship(
        self,
        from_node: Dict[str, Any],
        to_node: Dict[str, Any],
        relationship_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        创建节点间的关系
        
        Args:
            from_node: 起始节点
            to_node: 目标节点
            relationship_type: 关系类型
            properties: 关系属性
            
        Returns:
            是否创建成功
        """
        query = f"""
        MATCH (a), (b)
        WHERE a.id = $from_id AND b.id = $to_id
        CREATE (a)-[r:{relationship_type} $properties]->(b)
        RETURN r
        """
        await self.execute_query(query, {
            "from_id": from_node.get("id"),
            "to_id": to_node.get("id"),
            "properties": properties or {}
        })
        return True
    
    async def find_path(
        self,
        start_node_id: str,
        end_node_id: str,
        max_depth: int = 3
    ) -> List[Dict[str, Any]]:
        """
        查找两个节点之间的路径
        
        Args:
            start_node_id: 起始节点ID
            end_node_id: 目标节点ID
            max_depth: 最大深度
            
        Returns:
            路径列表
        """
        query = """
        MATCH path = (start {id: $start_id})-[*1..%d]-(end {id: $end_id})
        RETURN path
        LIMIT 10
        """ % max_depth
        
        return await self.execute_query(query, {
            "start_id": start_node_id,
            "end_id": end_node_id
        })
    
    async def search_nodes(
        self,
        label: str,
        property_name: str,
        search_text: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        搜索节点
        
        Args:
            label: 节点标签
            property_name: 要搜索的属性名
            search_text: 搜索文本
            limit: 返回结果限制
            
        Returns:
            匹配的节点列表
        """
        query = f"""
        MATCH (n:{label})
        WHERE n.{property_name} CONTAINS $search_text
        RETURN n
        LIMIT $limit
        """
        return await self.execute_query(query, {
            "search_text": search_text,
            "limit": limit
        })
    
    async def get_node_neighbors(
        self,
        node_id: str,
        direction: str = "both",
        depth: int = 1
    ) -> List[Dict[str, Any]]:
        """
        获取节点的邻居
        
        Args:
            node_id: 节点ID
            direction: 方向 (in, out, both)
            depth: 深度
            
        Returns:
            邻居节点列表
        """
        if direction == "in":
            pattern = "<-[*1..%d]-(n)" % depth
        elif direction == "out":
            pattern = "-[*1..%d]->(n)" % depth
        else:
            pattern = "-[*1..%d]-(n)" % depth
        
        query = f"""
        MATCH (start {{id: $node_id}}){pattern}
        RETURN DISTINCT n
        LIMIT 100
        """
        return await self.execute_query(query, {"node_id": node_id})


# 创建全局Neo4j客户端实例
neo4j_client = Neo4jClient()


async def get_neo4j_client() -> Neo4jClient:
    """
    获取Neo4j客户端实例
    用于依赖注入
    """
    if not neo4j_client.driver:
        await neo4j_client.connect()
    return neo4j_client