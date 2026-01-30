"""
Neo4j图数据库服务 - GraphRAG实现
"""

from typing import List, Dict, Any, Optional, Tuple
from neo4j import AsyncGraphDatabase
from loguru import logger
import json

from app.core.config import settings


class Neo4jService:
    """Neo4j图数据库服务"""
    
    def __init__(self):
        self.driver = None
        self.uri = settings.NEO4J_URI
        self.user = settings.NEO4J_USER
        self.password = settings.NEO4J_PASSWORD
    
    async def initialize(self):
        """初始化Neo4j连接"""
        try:
            self.driver = AsyncGraphDatabase.driver(
                self.uri,
                auth=(self.user, self.password)
            )
            
            # 测试连接
            await self.driver.verify_connectivity()
            
            # 创建索引和约束
            await self._create_constraints()
            
            logger.info('✅ Neo4j图数据库初始化完成')
            
        except Exception as e:
            logger.error(f'❌ Neo4j初始化失败: {str(e)}')
            self.driver = None
    
    async def _create_constraints(self):
        """创建数据库约束"""
        try:
            async with self.driver.session() as session:
                # 创建实体唯一性约束
                await session.run(
                    'CREATE CONSTRAINT entity_name IF NOT EXISTS '
                    'FOR (e:Entity) REQUIRE e.name IS UNIQUE'
                )
                
                logger.info('✅ Neo4j约束创建完成')
                
        except Exception as e:
            logger.warning(f'⚠️ 创建约束时出现警告: {str(e)}')
    
    async def add_entity(
        self,
        name: str,
        entity_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> Optional[int]:
        """添加实体节点"""
        try:
            if not self.driver:
                logger.warning('⚠️ Neo4j未连接，跳过实体添加')
                return None
            
            async with self.driver.session() as session:
                # 合并实体（如果存在则更新）
                props = {'name': name, 'type': entity_type}
                if properties:
                    props.update(properties)
                
                result = await session.run(
                    f'MERGE (e:Entity {{name: $name}}) '
                    f'SET e.type = $type, e += $props '
                    f'RETURN id(e) as id',
                    name=name, type=entity_type, props=properties or {}
                )
                
                record = await result.single()
                entity_id = record['id'] if record else None
                
                logger.info(f'✅ 添加实体: {name} ({entity_type})')
                return entity_id
                
        except Exception as e:
            logger.error(f'❌ 添加实体失败: {str(e)}')
            return None
    
    async def add_relationship(
        self,
        source_name: str,
        target_name: str,
        relation_type: str,
        properties: Optional[Dict[str, Any]] = None
    ) -> bool:
        """添加关系"""
        try:
            if not self.driver:
                logger.warning('⚠️ Neo4j未连接，跳过关系添加')
                return False
            
            async with self.driver.session() as session:
                # 创建关系
                props_str = ''
                if properties:
                    props_str = '{' + ', '.join([f'{k}: ${k}' for k in properties.keys()]) + '}'
                
                query = f'''
                MATCH (source:Entity {{name: $source_name}})
                MATCH (target:Entity {{name: $target_name}})
                MERGE (source)-[r:{relation_type}]->(target)
                '''
                
                params = {
                    'source_name': source_name,
                    'target_name': target_name
                }
                
                if properties:
                    query += f' SET r = $properties'
                    params['properties'] = properties
                
                await session.run(query, params)
                
                logger.info(f'✅ 添加关系: {source_name} -[{relation_type}]-> {target_name}')
                return True
                
        except Exception as e:
            logger.error(f'❌ 添加关系失败: {str(e)}')
            return False
    
    async def search_related_context(
        self,
        entities: List[str],
        max_hops: int = 3,
        limit: int = 20
    ) -> Dict[str, Any]:
        """搜索相关的图上下文"""
        try:
            if not self.driver or not entities:
                return {'nodes': [], 'relationships': []}
            
            async with self.driver.session() as session:
                # 构建Cypher查询
                entity_list = ', '.join([f"'{e}'" for e in entities])
                
                query = f'''
                MATCH path = (start:Entity)-[*1..{max_hops}]-(related:Entity)
                WHERE start.name IN [{entity_list}]
                RETURN 
                    collect(DISTINCT {{
                        name: start.name,
                        type: start.type,
                        id: elementId(start)
                    }}) + collect(DISTINCT {{
                        name: related.name,
                        type: related.type,
                        id: elementId(related)
                    }}) as nodes,
                    collect(DISTINCT {{
                        source: startNode(r).name,
                        target: endNode(r).name,
                        type: type(r),
                        id: elementId(r)
                    }}) as relationships
                LIMIT {limit}
                '''
                
                result = await session.run(query)
                record = await result.single()
                
                if record:
                    nodes = record['nodes'] or []
                    relationships = record['relationships'] or []
                    
                    # 去重
                    unique_nodes = {n['name']: n for n in nodes}.values()
                    unique_rels = {f\"{r['source']}-{r['type']}-{r['target']}\": r for r in relationships}.values()
                    
                    logger.info(f'✅ 图检索完成: {len(unique_nodes)} 个节点, {len(unique_rels)} 个关系')
                    
                    return {
                        'nodes': list(unique_nodes),
                        'relationships': list(unique_rels)
                    }
                
                return {'nodes': [], 'relationships': []}
                
        except Exception as e:
            logger.error(f'❌ 图上下文搜索失败: {str(e)}')
            return {'nodes': [], 'relationships': []}
    
    async def extract_entities(self, text: str) -> List[str]:
        """从文本中提取实体"""
        try:
            from app.services.llm.llm_service import llm_service
            
            # 使用LLM提取实体
            entities = await llm_service.extract_entities(text)
            
            return entities
            
        except Exception as e:
            logger.error(f'❌ 实体提取失败: {str(e)}')
            return []
    
    async def build_knowledge_graph(
        self,
        document_id: int,
        chunks: List[Dict[str, Any]]
    ) -> bool:
        """从文档构建知识图谱"""
        try:
            if not self.driver:
                logger.warning('⚠️ Neo4j未连接，跳过图谱构建')
                return False
            
            # 为每个分块提取实体和关系
            for chunk in chunks:
                content = chunk['content']
                
                # 提取实体
                entities = await self.extract_entities(content)
                
                # 添加实体到图
                for entity in entities:
                    await self.add_entity(entity, 'CONCEPT')
                
                # 提取关系（简化版，实际可以使用更复杂的NLP）
                for i in range(len(entities) - 1):
                    await self.add_relationship(
                        entities[i],
                        entities[i + 1],
                        'RELATED_TO'
                    )
            
            logger.info(f'✅ 知识图谱构建完成: 文档 {document_id}')
            return True
            
        except Exception as e:
            logger.error(f'❌ 知识图谱构建失败: {str(e)}')
            return False
    
    async def get_graph_statistics(self) -> Dict[str, Any]:
        """获取图统计信息"""
        try:
            if not self.driver:
                return {'status': 'disconnected'}
            
            async with self.driver.session() as session:
                # 节点数量
                node_result = await session.run('MATCH (n) RETURN count(n) as count')
                node_record = await node_result.single()
                node_count = node_record['count'] if node_record else 0
                
                # 关系数量
                rel_result = await session.run('MATCH ()-[r]->() RETURN count(r) as count')
                rel_record = await rel_result.single()
                rel_count = rel_record['count'] if rel_record else 0
                
                # 实体类型分布
                type_result = await session.run(
                    'MATCH (n) RETURN n.type as type, count(n) as count '
                    'ORDER BY count DESC LIMIT 10'
                )
                type_records = await type_result.data()
                
                return {
                    'status': 'connected',
                    'node_count': node_count,
                    'relationship_count': rel_count,
                    'entity_types': type_records
                }
                
        except Exception as e:
            logger.error(f'❌ 获取图统计失败: {str(e)}')
            return {'status': 'error', 'error': str(e)}
    
    async def execute_query(self, query: str) -> List[Dict[str, Any]]:
        """执行自定义Cypher查询"""
        try:
            if not self.driver:
                return []
            
            async with self.driver.session() as session:
                result = await session.run(query)
                records = await result.data()
                
                return records
                
        except Exception as e:
            logger.error(f'❌ 执行查询失败: {str(e)}')
            return []
    
    async def close(self):
        """关闭连接"""
        if self.driver:
            await self.driver.close()
            logger.info('✅ Neo4j连接已关闭')


# 单例实例
neo4j_service = Neo4jService()