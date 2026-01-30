'''
GraphRAG知识图谱服务
'''
from neo4j import AsyncGraphDatabase
from typing import List, Dict, Optional, Any, Tuple
from loguru import logger
import json
import re
from config import settings

class GraphRAGService:
    '''GraphRAG知识图谱服务类'''
    
    def __init__(self):
        self.driver = None
        self.llm = None
        
    async def initialize(self):
        '''初始化GraphRAG服务'''
        try:
            # 连接Neo4j
            self.driver = AsyncGraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            
            # 测试连接
            await self.driver.verify_connectivity()
            logger.info('✅ Neo4j连接成功')
            
            # 初始化LLM用于实体抽取
            from langchain_openai import ChatOpenAI
            self.llm = ChatOpenAI(
                openai_api_key=settings.OPENAI_API_KEY,
                openai_api_base=settings.OPENAI_API_BASE,
                model=settings.OPENAI_MODEL,
                temperature=0
            )
            
            logger.info('✅ GraphRAG服务初始化成功')
            
        except Exception as e:
            logger.error(f'❌ GraphRAG服务初始化失败: {str(e)}')
            raise
            
    async def close(self):
        '''关闭Neo4j连接'''
        if self.driver:
            await self.driver.close()
            logger.info('Neo4j连接已关闭')
            
    async def create_constraints(self):
        '''创建数据库约束和索引'''
        queries = [
            'CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE',
            'CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE',
            'CREATE INDEX entity_type IF NOT EXISTS FOR (e:Entity) ON (e.type)',
            'CREATE INDEX relation_type IF NOT EXISTS FOR ()-[r:RELATED_TO]-() ON (r.type)'
        ]
        
        async with self.driver.session() as session:
            for query in queries:
                try:
                    await session.run(query)
                except Exception as e:
                    logger.warning(f'创建约束/索引时出现警告: {str(e)}')
                    
        logger.info('数据库约束和索引创建完成')
        
    async def extract_entities(self, text: str) -> List[Dict]:
        '''从文本中抽取实体和关系'''
        try:
            prompt = f'''请从以下文本中抽取实体和关系。以JSON格式返回。

文本：
{text}

请返回以下格式的JSON：
{{
    "entities": [
        {{"name": "实体名称", "type": "实体类型", "description": "实体描述"}}
    ],
    "relations": [
        {{"source": "源实体", "target": "目标实体", "type": "关系类型", "description": "关系描述"}}
    ]
}}

注意：
1. 实体类型可以是：人物、组织、产品、概念、地点等
2. 关系类型可以是：包含、属于、相关、依赖、相似等
3. 只返回JSON，不要其他内容'''
            
            response = await self.llm.ainvoke(prompt)
            result_text = response.content
            
            # 提取JSON
            json_match = re.search(r'\{[\s\S]*\}', result_text)
            if json_match:
                result = json.loads(json_match.group())
                return result
            else:
                logger.warning('未能从响应中提取JSON')
                return {'entities': [], 'relations': []}
                
        except Exception as e:
            logger.error(f'实体抽取失败: {str(e)}')
            return {'entities': [], 'relations': []}
            
    async def add_entity(self, name: str, entity_type: str, description: str = '', metadata: Dict = None) -> int:
        '''添加实体节点'''
        query = '''
        MERGE (e:Entity {name: $name})
        SET e.type = $type,
            e.description = $description,
            e.metadata = $metadata,
            e.updated_at = datetime()
        RETURN id(e) as id
        '''
        
        async with self.driver.session() as session:
            result = await session.run(
                query,
                name=name,
                type=entity_type,
                description=description,
                metadata=metadata or {}
            )
            record = await result.single()
            return record['id'] if record else None
            
    async def add_relation(self, source_name: str, target_name: str, relation_type: str, 
                          description: str = '', metadata: Dict = None) -> bool:
        '''添加实体间的关系'''
        query = '''
        MATCH (source:Entity {name: $source_name})
        MATCH (target:Entity {name: $target_name})
        MERGE (source)-[r:RELATED_TO]->(target)
        SET r.type = $relation_type,
            r.description = $description,
            r.metadata = $metadata,
            r.updated_at = datetime()
        RETURN r
        '''
        
        async with self.driver.session() as session:
            result = await session.run(
                query,
                source_name=source_name,
                target_name=target_name,
                relation_type=relation_type,
                description=description,
                metadata=metadata or {}
            )
            return await result.single() is not None
            
    async def build_graph_from_text(self, text: str, knowledge_base_id: int) -> Dict[str, int]:
        '''从文本构建知识图谱'''
        extraction_result = await self.extract_entities(text)
        
        entity_count = 0
        relation_count = 0
        
        # 添加实体
        entity_map = {}
        for entity in extraction_result.get('entities', []):
            entity_id = await self.add_entity(
                name=entity['name'],
                entity_type=entity['type'],
                description=entity.get('description', ''),
                metadata={'knowledge_base_id': knowledge_base_id}
            )
            if entity_id:
                entity_map[entity['name']] = entity_id
                entity_count += 1
                
        # 添加关系
        for relation in extraction_result.get('relations', []):
            success = await self.add_relation(
                source_name=relation['source'],
                target_name=relation['target'],
                relation_type=relation['type'],
                description=relation.get('description', ''),
                metadata={'knowledge_base_id': knowledge_base_id}
            )
            if success:
                relation_count += 1
                
        logger.info(f'知识图谱构建完成: {entity_count} 个实体, {relation_count} 个关系')
        return {
            'entities': entity_count,
            'relations': relation_count
        }
        
    async def graph_search(self, query: str, max_depth: int = 2) -> List[Dict]:
        '''图数据库搜索'''
        # 首先抽取查询中的实体
        extraction_result = await self.extract_entities(query)
        entities = extraction_result.get('entities', [])
        
        if not entities:
            return []
            
        results = []
        
        for entity in entities[:3]:  # 限制查询前3个实体
            query_cypher = '''
            MATCH (e:Entity {name: $entity_name})
            CALL apoc.path.subgraphAll(e, {
                maxLevel: $max_depth,
                relationshipFilter: 'RELATED_TO'
            })
            YIELD nodes, relationships
            RETURN nodes, relationships
            LIMIT 10
            '''
            
            async with self.driver.session() as session:
                result = await session.run(
                    query_cypher,
                    entity_name=entity['name'],
                    max_depth=max_depth
                )
                
                async for record in result:
                    nodes = record['nodes']
                    relationships = record['relationships']
                    
                    # 格式化结果
                    formatted_nodes = [
                        {
                            'id': node.element_id,
                            'name': node.get('name'),
                            'type': node.get('type'),
                            'description': node.get('description')
                        }
                        for node in nodes
                    ]
                    
                    formatted_rels = [
                        {
                            'source': rel.start_node.get('name'),
                            'target': rel.end_node.get('name'),
                            'type': rel.get('type'),
                            'description': rel.get('description')
                        }
                        for rel in relationships
                    ]
                    
                    results.append({
                        'nodes': formatted_nodes,
                        'relationships': formatted_rels
                    })
                    
        return results
        
    async def get_entity_context(self, entity_name: str, max_hops: int = 2) -> str:
        '''获取实体的上下文信息'''
        query = '''
        MATCH (e:Entity {name: $entity_name})
        OPTIONAL MATCH (e)-[r1:RELATED_TO]-(e1:Entity)
        OPTIONAL MATCH (e1)-[r2:RELATED_TO]-(e2:Entity)
        WITH DISTINCT e, e1, e2, r1, r2
        WHERE e2 IS NULL OR e2 <> e
        RETURN 
            collect(DISTINCT {
                entity: e.name,
                type: e.type,
                description: e.description
            })[0] as center,
            collect(DISTINCT {
                entity: e1.name,
                type: e1.type,
                relation: r1.type,
                description: e1.description
            }) as context
        '''
        
        async with self.driver.session() as session:
            result = await session.run(query, entity_name=entity_name)
            record = await result.single()
            
            if record:
                center = record['center']
                context = record['context']
                
                context_str = f'核心实体: {center["entity"]} ({center["type"]})\n'
                context_str += f'描述: {center["description"]}\n\n'
                context_str += '相关实体:\n'
                
                for ctx in context:
                    if ctx['entity'] != entity_name:
                        context_str += f'- {ctx["entity"]} ({ctx["type"]}) - {ctx["relation"]} - {ctx["description"]}\n'
                        
                return context_str
            return ''
            
    async def get_graph_statistics(self) -> Dict:
        '''获取图谱统计信息'''
        queries = {
            'total_entities': 'MATCH (e:Entity) RETURN count(e) as count',
            'total_relations': 'MATCH ()-[r:RELATED_TO]->() RETURN count(r) as count',
            'entity_types': 'MATCH (e:Entity) RETURN DISTINCT e.type as type, count(e) as count',
            'relation_types': 'MATCH ()-[r:RELATED_TO]->() RETURN DISTINCT r.type as type, count(r) as count'
        }
        
        stats = {}
        async with self.driver.session() as session:
            for key, query in queries.items():
                result = await session.run(query)
                if key in ['total_entities', 'total_relations']:
                    record = await result.single()
                    stats[key] = record['count'] if record else 0
                else:
                    stats[key] = []
                    async for record in result:
                        stats[key].append({
                            'type': record['type'],
                            'count': record['count']
                        })
                        
        return stats
        
    async def cleanup(self):
        '''清理资源'''
        await self.close()