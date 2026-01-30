from typing import List, Dict, Any, Optional, Tuple
from neo4j import GraphDatabase
from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.graph_stores.neo4j import Neo4jGraphStore
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.core import KnowledgeGraphIndex, Document
from llama_index.core.node_parser import SentenceSplitter
from loguru import logger
import json
import re
from app.core.config import settings

class GraphDatabaseManager:
    """图数据库管理器"""
    
    def __init__(self):
        self.driver = None
        self._connect()
    
    def _connect(self):
        """连接到Neo4j"""
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            self.driver.verify_connectivity()
            logger.info(f'Connected to Neo4j at {settings.NEO4J_URI}')
        except Exception as e:
            logger.error(f'Failed to connect to Neo4j: {e}')
            self.driver = None
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
    
    def execute_query(self, query: str, params: Dict = None) -> List[Dict]:
        """执行Cypher查询"""
        if not self.driver:
            logger.error('Neo4j driver not initialized')
            return []
        
        try:
            with self.driver.session() as session:
                result = session.run(query, params or {})
                return [record.data() for record in result]
        except Exception as e:
            logger.error(f'Query execution failed: {e}')
            return []
    
    def create_constraints(self):
        """创建数据库约束"""
        constraints = [
            'CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE',
            'CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE',
            'CREATE CONSTRAINT chunk_id IF NOT EXISTS FOR (c:Chunk) REQUIRE c.id IS UNIQUE'
        ]
        
        for constraint in constraints:
            try:
                self.execute_query(constraint)
                logger.info(f'Created constraint: {constraint[:50]}...')
            except Exception as e:
                logger.warning(f'Constraint may already exist: {e}')

class EntityExtractor:
    """实体抽取器"""
    
    def __init__(self):
        from openai import OpenAI as OpenAIClient
        self.client = OpenAIClient(api_key=settings.OPENAI_API_KEY)
    
    async def extract_entities(self, text: str) -> Dict[str, Any]:
        """从文本中抽取实体和关系"""
        prompt = f"""从以下文本中抽取关键实体和关系，返回JSON格式：

文本：{text}

返回格式（不要包含markdown标记）：
{{
    "entities": [{{"name": "实体名", "type": "类型"}}],
    "relationships": [{{"source": "源实体", "target": "目标实体", "relation": "关系"}}]
}}"""
        
        try:
            response = self.client.chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{'role': 'user', 'content': prompt}],
                temperature=0.1
            )
            
            result_text = response.choices[0].message.content.strip()
            # 清理markdown标记
            result_text = result_text.replace('```json', '').replace('```', '').strip()
            
            return json.loads(result_text)
        except Exception as e:
            logger.error(f'Entity extraction failed: {e}')
            return {'entities': [], 'relationships': []}

class GraphRAGService:
    """GraphRAG服务"""
    
    def __init__(self):
        self.db_manager = GraphDatabaseManager()
        self.entity_extractor = EntityExtractor()
        self.node_parser = SentenceSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP
        )
        # 初始化时创建约束
        self.db_manager.create_constraints()
    
    async def build_graph_from_documents(
        self,
        documents: List[Document],
        knowledge_base_id: int
    ) -> bool:
        """从文档构建知识图谱"""
        try:
            for doc in documents:
                # 分块
                nodes = self.node_parser.get_nodes_from_documents([doc])
                
                # 抽取实体
                for node in nodes:
                    entities_data = await self.entity_extractor.extract_entities(
                        node.text
                    )
                    
                    # 创建实体节点
                    for entity in entities_data.get('entities', []):
                        self._create_entity_node(
                            entity['name'],
                            entity['type'],
                            knowledge_base_id
                        )
                    
                    # 创建关系
                    for rel in entities_data.get('relationships', []):
                        self._create_relationship(
                            rel['source'],
                            rel['target'],
                            rel['relation'],
                            knowledge_base_id
                        )
            
            logger.info(f'Graph built for knowledge base {knowledge_base_id}')
            return True
        except Exception as e:
            logger.error(f'Failed to build graph: {e}')
            return False
    
    def _create_entity_node(self, name: str, entity_type: str, kb_id: int):
        """创建实体节点"""
        query = """
        MERGE (e:Entity {name: $name})
        ON CREATE SET e.type = $type, e.kb_id = $kb_id, e.created_at = datetime()
        RETURN e
        """
        self.db_manager.execute_query(query, {
            'name': name,
            'type': entity_type,
            'kb_id': kb_id
        })
    
    def _create_relationship(self, source: str, target: str, relation: str, kb_id: int):
        """创建关系"""
        query = """
        MATCH (s:Entity {name: $source})
        MATCH (t:Entity {name: $target})
        MERGE (s)-[r:RELATES_TO {name: $relation}]->(t)
        ON CREATE SET r.kb_id = $kb_id, r.created_at = datetime()
        RETURN r
        """
        self.db_manager.execute_query(query, {
            'source': source,
            'target': target,
            'relation': relation,
            'kb_id': kb_id
        })
    
    async def graph_retrieve(
        self,
        query: str,
        knowledge_base_id: int,
        max_depth: int = 3
    ) -> List[Dict[str, Any]]:
        """基于知识图谱的检索"""
        # 先抽取查询中的实体
        entities_data = await self.entity_extractor.extract_entities(query)
        entities = [e['name'] for e in entities_data.get('entities', [])]
        
        if not entities:
            return []
        
        results = []
        for entity in entities:
            # 执行图遍历查询
            cypher_query = f"""
            MATCH path = (e:Entity {{name: $entity}})-[*1..{max_depth}]-(related)
            WHERE e.kb_id = $kb_id
            RETURN e, related, relationships(path) as rels
            LIMIT 10
            """
            
            records = self.db_manager.execute_query(cypher_query, {
                'entity': entity,
                'kb_id': knowledge_base_id
            })
            
            results.extend(records)
        
        logger.info(f'Graph retrieval found {len(results)} related entities')
        return results
    
    async def contextual_retrieve(
        self,
        query: str,
        knowledge_base_id: int
    ) -> Dict[str, Any]:
        """上下文感知的图检索"""
        # 获取相关实体和关系
        graph_results = await self.graph_retrieve(query, knowledge_base_id)
        
        # 构建上下文描述
        context_parts = []
        for record in graph_results:
            if 'e' in record and 'related' in record:
                entity = record['e']
                related = record['related']
                rels = record.get('rels', [])
                
                context = f"{entity.get('name', '')} "
                for rel in rels:
                    if hasattr(rel, 'type'):
                        context += f"-[{rel.type}]-> "
                context += f"{related.get('name', '')}"
                context_parts.append(context)
        
        return {
            'entities': [r.get('e', {}) for r in graph_results],
            'relationships': graph_results,
            'context': '\n'.join(context_parts)
        }
    
    def get_graph_statistics(self, knowledge_base_id: int) -> Dict[str, int]:
        """获取图谱统计信息"""
        stats = {}
        
        # 统计实体数量
        entity_query = """
        MATCH (e:Entity)
        WHERE e.kb_id = $kb_id
        RETURN count(e) as count
        """
        result = self.db_manager.execute_query(entity_query, {'kb_id': knowledge_base_id})
        stats['entity_count'] = result[0]['count'] if result else 0
        
        # 统计关系数量
        rel_query = """
        MATCH ()-[r:RELATES_TO]->()
        WHERE r.kb_id = $kb_id
        RETURN count(r) as count
        """
        result = self.db_manager.execute_query(rel_query, {'kb_id': knowledge_base_id})
        stats['relationship_count'] = result[0]['count'] if result else 0
        
        return stats

# 创建全局实例
graph_rag_service = GraphRAGService()