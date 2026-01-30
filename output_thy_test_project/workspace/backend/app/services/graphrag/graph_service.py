from typing import List, Dict, Any, Optional
from neo4j import GraphDatabase
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from app.core.config import settings
from loguru import logger
import json
import re


class GraphRAGService:
    def __init__(self):
        self.driver = None
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_API_BASE,
            model=settings.OPENAI_MODEL,
            temperature=0
        )
        self._connect()
    
    def _connect(self):
        """连接Neo4j数据库"""
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            # 测试连接
            self.driver.verify_connectivity()
            logger.info(f'Neo4j连接成功: {settings.NEO4J_URI}')
        except Exception as e:
            logger.error(f'Neo4j连接失败: {str(e)}')
            raise
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
    
    def _extract_entities_and_relations(self, text: str) -> Dict[str, Any]:
        """使用LLM提取实体和关系"""
        try:
            prompt = PromptTemplate(
                template="""你是一个专业的知识图谱构建助手。请从以下文本中提取实体和关系。

文本:
{text}

请以JSON格式返回结果，格式如下:
{{
    "entities": [
        {{"name": "实体名称", "type": "实体类型", "description": "实体描述"}}
    ],
    "relations": [
        {{"source": "源实体", "target": "目标实体", "relation": "关系类型", "description": "关系描述"}}
    ]
}}

实体类型包括: 人名、组织、产品、概念、技术、地点等
关系类型包括: 属于、包含、使用、相关、位于等

只返回JSON，不要其他内容。""",
                input_variables=['text']
            )
            
            chain = prompt | self.llm
            result = chain.invoke({'text': text})
            content = result.content
            
            # 尝试解析JSON
            # 移除可能的markdown代码块标记
            content = re.sub(r'```json\s*', '', content)
            content = re.sub(r'```\s*', '', content)
            
            data = json.loads(content)
            return data
            
        except Exception as e:
            logger.error(f'实体关系提取失败: {str(e)}')
            return {'entities': [], 'relations': []}
    
    def create_entity(self, name: str, entity_type: str, description: str = '') -> Dict[str, Any]:
        """创建实体节点"""
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MERGE (e:Entity {name: $name})
                    ON CREATE SET e.type = $type, e.description = $description, e.created_at = datetime()
                    ON MATCH SET e.description = $description, e.updated_at = datetime()
                    RETURN e
                    """,
                    name=name,
                    type=entity_type,
                    description=description
                )
                record = result.single()
                return dict(record['e'])
        except Exception as e:
            logger.error(f'创建实体失败: {str(e)}')
            raise
    
    def create_relation(self, source: str, target: str, relation_type: str, description: str = '') -> bool:
        """创建关系"""
        try:
            with self.driver.session() as session:
                session.run(
                    """
                    MATCH (source:Entity {name: $source})
                    MATCH (target:Entity {name: $target})
                    MERGE (source)-[r:RELATION {type: $relation_type}]->(target)
                    ON CREATE SET r.description = $description, r.created_at = datetime()
                    ON MATCH SET r.description = $description, r.updated_at = datetime()
                    """,
                    source=source,
                    target=target,
                    relation_type=relation_type,
                    description=description
                )
                return True
        except Exception as e:
            logger.error(f'创建关系失败: {str(e)}')
            return False
    
    def build_graph_from_text(self, text: str) -> Dict[str, Any]:
        """从文本构建知识图谱"""
        try:
            # 提取实体和关系
            extracted = self._extract_entities_and_relations(text)
            
            entities_created = 0
            relations_created = 0
            
            # 创建实体
            for entity in extracted.get('entities', []):
                self.create_entity(
                    name=entity['name'],
                    entity_type=entity['type'],
                    description=entity.get('description', '')
                )
                entities_created += 1
            
            # 创建关系
            for relation in extracted.get('relations', []):
                self.create_relation(
                    source=relation['source'],
                    target=relation['target'],
                    relation_type=relation['relation'],
                    description=relation.get('description', '')
                )
                relations_created += 1
            
            logger.info(f'知识图谱构建完成: {entities_created}个实体, {relations_created}个关系')
            return {
                'entities_created': entities_created,
                'relations_created': relations_created
            }
            
        except Exception as e:
            logger.error(f'构建知识图谱失败: {str(e)}')
            raise
    
    def search_entity(self, entity_name: str) -> List[Dict[str, Any]]:
        """搜索实体"""
        try:
            with self.driver.session() as session:
                result = session.run(
                    """
                    MATCH (e:Entity)
                    WHERE e.name CONTAINS $name
                    RETURN e
                    LIMIT 10
                    """,
                    name=entity_name
                )
                
                entities = []
                for record in result:
                    entities.append(dict(record['e']))
                
                return entities
        except Exception as e:
            logger.error(f'搜索实体失败: {str(e)}')
            return []
    
    def get_entity_relations(self, entity_name: str, depth: int = 2) -> Dict[str, Any]:
        """获取实体的关系网络"""
        try:
            with self.driver.session() as session:
                result = session.run(
                    f"""
                    MATCH path = (e:Entity {{name: $name}})-[*1..{depth}]-(related)
                    RETURN e, relationships(path) as rels, nodes(path) as nodes
                    LIMIT 50
                    """,
                    name=entity_name
                )
                
                relations = []
                nodes_set = set()
                
                for record in result:
                    entity = dict(record['e'])
                    for rel in record['rels']:
                        relations.append({
                            'source': rel.start_node['name'],
                            'target': rel.end_node['name'],
                            'type': rel['type'],
                            'description': rel.get('description', '')
                        })
                    for node in record['nodes']:
                        nodes_set.add(node['name'])
                
                return {
                    'entity': entity,
                    'relations': relations,
                    'connected_entities': list(nodes_set)
                }
        except Exception as e:
            logger.error(f'获取实体关系失败: {str(e)}')
            return {}
    
    def query_graph(self, cypher_query: str) -> List[Dict[str, Any]]:
        """执行Cypher查询"""
        try:
            with self.driver.session() as session:
                result = session.run(cypher_query)
                
                records = []
                for record in result:
                    records.append(dict(record))
                
                return records
        except Exception as e:
            logger.error(f'图谱查询失败: {str(e)}')
            return []
    
    def graph_rag_search(self, query: str) -> List[Dict[str, Any]]:
        """基于图谱的增强检索"""
        try:
            # 1. 提取查询中的实体
            extracted = self._extract_entities_and_relations(query)
            entities = extracted.get('entities', [])
            
            if not entities:
                # 如果没有提取到实体，返回空结果
                return []
            
            # 2. 查询相关实体的关系网络
            all_contexts = []
            for entity in entities[:3]:  # 限制最多查询3个实体
                relations = self.get_entity_relations(entity['name'], depth=2)
                if relations:
                    all_contexts.append(relations)
            
            return all_contexts
            
        except Exception as e:
            logger.error(f'图谱RAG检索失败: {str(e)}')
            return []
    
    def get_graph_statistics(self) -> Dict[str, Any]:
        """获取图谱统计信息"""
        try:
            with self.driver.session() as session:
                # 统计实体数量
                entity_count = session.run("MATCH (e:Entity) RETURN count(e) as count").single()['count']
                
                # 统计关系数量
                relation_count = session.run("MATCH ()-[r:RELATION]->() RETURN count(r) as count").single()['count']
                
                # 统计实体类型分布
                type_distribution = session.run("""
                    MATCH (e:Entity)
                    RETURN e.type as type, count(e) as count
                    ORDER BY count DESC
                    LIMIT 10
                """)
                
                types = {}
                for record in type_distribution:
                    types[record['type']] = record['count']
                
                return {
                    'entity_count': entity_count,
                    'relation_count': relation_count,
                    'type_distribution': types
                }
        except Exception as e:
            logger.error(f'获取图谱统计失败: {str(e)}')
            return {}
    
    def clear_graph(self) -> bool:
        """清空图谱"""
        try:
            with self.driver.session() as session:
                session.run("MATCH (n) DETACH DELETE n")
                logger.info('知识图谱已清空')
                return True
        except Exception as e:
            logger.error(f'清空图谱失败: {str(e)}')
            return False


# 全局GraphRAG服务实例
graph_service = GraphRAGService()