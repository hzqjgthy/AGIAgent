from neo4j import GraphDatabase
from typing import List, Dict, Any, Optional, Tuple
from app.core.config import settings
from app.db.database import get_neo4j
from loguru import logger
import re
import spacy
import json

class GraphService:
    """知识图谱服务"""
    
    def __init__(self):
        self.driver = None
        self.nlp = None
        self._initialize_nlp()
    
    def _initialize_nlp(self):
        """初始化NLP模型"""
        try:
            logger.info('Loading spaCy NLP model...')
            # 使用英文模型作为默认，实际使用时可以下载中文模型
            try:
                self.nlp = spacy.load(settings.ENTITY_EXTRACTION_MODEL)
                logger.info(f'✅ spaCy model loaded: {settings.ENTITY_EXTRACTION_MODEL}')
            except OSError:
                logger.warning(f'Model {settings.ENTITY_EXTRACTION_MODEL} not found, using blank model')
                self.nlp = spacy.blank('en')
                logger.info('✅ Using blank spaCy model')
        except Exception as e:
            logger.error(f'❌ Failed to load NLP model: {str(e)}')
            self.nlp = None
    
    def _get_driver(self):
        """获取Neo4j驱动"""
        if self.driver is None:
            self.driver = get_neo4j()
        return self.driver
    
    def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """
        从文本中提取实体
        
        Args:
            text: 输入文本
            
        Returns:
            提取的实体列表
        """
        try:
            if not self.nlp:
                return []
            
            doc = self.nlp(text)
            entities = []
            
            # 提取命名实体
            for ent in doc.ents:
                entities.append({
                    'text': ent.text,
                    'label': ent.label_,
                    'start': ent.start_char,
                    'end': ent.end_char,
                    'confidence': 0.8
                })
            
            # 提取名词短语作为候选实体
            for chunk in doc.noun_chunks:
                if len(chunk.text.split()) <= 3:  # 限制短语长度
                    entities.append({
                        'text': chunk.text,
                        'label': 'NOUN_PHRASE',
                        'start': chunk.start_char,
                        'end': chunk.end_char,
                        'confidence': 0.6
                    })
            
            # 去重
            seen = set()
            unique_entities = []
            for entity in entities:
                key = (entity['text'].lower(), entity['label'])
                if key not in seen:
                    seen.add(key)
                    unique_entities.append(entity)
            
            logger.info(f'✅ Extracted {len(unique_entities)} entities')
            return unique_entities
        except Exception as e:
            logger.error(f'❌ Failed to extract entities: {str(e)}')
            return []
    
    def extract_relations(self, text: str, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        从文本中提取关系
        
        Args:
            text: 输入文本
            entities: 已提取的实体列表
            
        Returns:
            提取的关系列表
        """
        try:
            relations = []
            entity_texts = {e['text']: e for e in entities}
            
            # 简单的模式匹配提取关系
            patterns = [
                (r'(\w+(?:\s+\w+)*)\s+是\s+(\w+(?:\s+\w+)*)', 'IS_A'),
                (r'(\w+(?:\s+\w+)*)\s+包含\s+(\w+(?:\s+\w+)*)', 'CONTAINS'),
                (r'(\w+(?:\s+\w+)*)\s+位于\s+(\w+(?:\s+\w+)*)', 'LOCATION_OF'),
                (r'(\w+(?:\s+\w+)*)\s+生产\s+(\w+(?:\s+\w+)*)', 'MANUFACTURES'),
                (r'(\w+(?:\s+\w+)*)\s+属于\s+(\w+(?:\s+\w+)*)', 'PART_OF'),
            ]
            
            for pattern, relation_type in patterns:
                matches = re.finditer(pattern, text)
                for match in matches:
                    entity1_text = match.group(1)
                    entity2_text = match.group(2)
                    
                    if entity1_text in entity_texts and entity2_text in entity_texts:
                        relations.append({
                            'source': entity1_text,
                            'target': entity2_text,
                            'type': relation_type,
                            'confidence': 0.7,
                            'evidence': match.group(0)
                        })
            
            logger.info(f'✅ Extracted {len(relations)} relations')
            return relations
        except Exception as e:
            logger.error(f'❌ Failed to extract relations: {str(e)}')
            return []
    
    def create_entity_node(self, name: str, entity_type: str, properties: Optional[Dict] = None) -> str:
        """
        创建实体节点
        
        Args:
            name: 实体名称
            entity_type: 实体类型
            properties: 额外属性
            
        Returns:
            节点ID
        """
        try:
            driver = self._get_driver()
            with driver.session() as session:
                result = session.run(
                    '''
                    MERGE (e:Entity {name: $name})
                    ON CREATE SET 
                        e.type = $type,
                        e.created_at = datetime(),
                        e.properties = $properties
                    ON MATCH SET 
                        e.mention_count = coalesce(e.mention_count, 0) + 1,
                        e.updated_at = datetime()
                    RETURN e.name as name, elementId(e) as id
                    ''',
                    name=name,
                    type=entity_type,
                    properties=json.dumps(properties or {})
                )
                record = result.single()
                logger.info(f'✅ Created/updated entity node: {name}')
                return record['id']
        except Exception as e:
            logger.error(f'❌ Failed to create entity node: {str(e)}')
            return ''
    
    def create_relation(
        self,
        source_name: str,
        target_name: str,
        relation_type: str,
        properties: Optional[Dict] = None
    ) -> str:
        """
        创建关系
        
        Args:
            source_name: 源实体名称
            target_name: 目标实体名称
            relation_type: 关系类型
            properties: 额外属性
            
        Returns:
            关系ID
        """
        try:
            driver = self._get_driver()
            with driver.session() as session:
                result = session.run(
                    '''
                    MATCH (source:Entity {name: $source_name})
                    MATCH (target:Entity {name: $target_name})
                    MERGE (source)-[r:RELATION {type: $relation_type}]->(target)
                    ON CREATE SET 
                        r.created_at = datetime(),
                        r.properties = $properties,
                        r.mention_count = 1
                    ON MATCH SET 
                        r.mention_count = coalesce(r.mention_count, 0) + 1,
                        r.updated_at = datetime()
                    RETURN elementId(r) as id
                    ''',
                    source_name=source_name,
                    target_name=target_name,
                    relation_type=relation_type,
                    properties=json.dumps(properties or {})
                )
                record = result.single()
                if record:
                    logger.info(f'✅ Created/updated relation: {source_name} -{relation_type}-> {target_name}')
                    return record['id']
                return ''
        except Exception as e:
            logger.error(f'❌ Failed to create relation: {str(e)}')
            return ''
    
    def build_graph_from_text(self, text: str, document_id: Optional[int] = None) -> Dict[str, Any]:
        """
        从文本构建知识图谱
        
        Args:
            text: 输入文本
            document_id: 关联的文档ID
            
        Returns:
            构建结果统计
        """
        try:
            # 提取实体
            entities = self.extract_entities(text)
            if not entities:
                logger.warning('No entities extracted from text')
                return {'entities': 0, 'relations': 0}
            
            # 提取关系
            relations = self.extract_relations(text, entities)
            
            # 创建实体节点
            entity_ids = {}
            for entity in entities:
                entity_id = self.create_entity_node(
                    name=entity['text'],
                    entity_type=entity['label'],
                    properties={
                        'confidence': entity['confidence'],
                        'document_id': document_id
                    }
                )
                entity_ids[entity['text']] = entity_id
            
            # 创建关系
            relation_count = 0
            for relation in relations:
                rel_id = self.create_relation(
                    source_name=relation['source'],
                    target_name=relation['target'],
                    relation_type=relation['type'],
                    properties={
                        'confidence': relation['confidence'],
                        'evidence': relation['evidence'],
                        'document_id': document_id
                    }
                )
                if rel_id:
                    relation_count += 1
            
            logger.info(f'✅ Built graph: {len(entities)} entities, {relation_count} relations')
            return {
                'entities': len(entities),
                'relations': relation_count,
                'entity_ids': entity_ids
            }
        except Exception as e:
            logger.error(f'❌ Failed to build graph from text: {str(e)}')
            return {'entities': 0, 'relations': 0, 'error': str(e)}
    
    def traverse_graph(
        self,
        start_entity: str,
        max_depth: int = 2,
        relation_types: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        遍历知识图谱
        
        Args:
            start_entity: 起始实体名称
            max_depth: 最大遍历深度
            relation_types: 限制的关系类型列表
            
        Returns:
            遍历结果
        """
        try:
            driver = self._get_driver()
            with driver.session() as session:
                # 构建Cypher查询
                relation_filter = ''
                if relation_types:
                    types_str = '|'.join(relation_types)
                    relation_filter = f':{types_str}'
                
                query = f'''
                MATCH path = (e:Entity {{name: $start_entity}})-[r:RELATION{relation_filter}*1..{max_depth}]-(related:Entity)
                RETURN e.name as start, related.name as end,
                       [rel in relationships(path) | rel.type] as relations,
                       length(path) as depth
                LIMIT 50
                '''
                
                result = session.run(query, start_entity=start_entity)
                
                traversals = []
                for record in result:
                    traversals.append({
                        'start': record['start'],
                        'end': record['end'],
                        'relations': record['relations'],
                        'depth': record['depth']
                    })
                
                logger.info(f'✅ Graph traversal returned {len(traversals)} results')
                return traversals
        except Exception as e:
            logger.error(f'❌ Failed to traverse graph: {str(e)}')
            return []
    
    def find_shortest_path(
        self,
        entity1: str,
        entity2: str
    ) -> Optional[List[Dict[str, Any]]]:
        """
        查找两个实体之间的最短路径
        
        Args:
            entity1: 第一个实体
            entity2: 第二个实体
            
        Returns:
            路径节点列表
        """
        try:
            driver = self._get_driver()
            with driver.session() as session:
                result = session.run(
                    '''
                    MATCH path = shortestPath(
                        (e1:Entity {name: $entity1})-[:RELATION*]-(e2:Entity {name: $entity2})
                    )
                    RETURN [node in nodes(path) | {
                        name: node.name,
                        type: node.type
                    }] as path_nodes,
                    [rel in relationships(path) | rel.type] as path_relations
                    ''',
                    entity1=entity1,
                    entity2=entity2
                )
                
                record = result.single()
                if record:
                    logger.info(f'✅ Found path between {entity1} and {entity2}')
                    return {
                        'nodes': record['path_nodes'],
                        'relations': record['path_relations']
                    }
                return None
        except Exception as e:
            logger.error(f'❌ Failed to find shortest path: {str(e)}')
            return None
    
    def get_entity_context(self, entity_name: str) -> Dict[str, Any]:
        """
        获取实体的上下文信息
        
        Args:
            entity_name: 实体名称
            
        Returns:
            实体上下文
        """
        try:
            driver = self._get_driver()
            with driver.session() as session:
                # 获取实体信息
                entity_result = session.run(
                    'MATCH (e:Entity {name: $name}) RETURN e',
                    name=entity_name
                )
                entity = entity_result.single()
                
                if not entity:
                    return {}
                
                # 获取相关实体
                related_result = session.run(
                    '''
                    MATCH (e:Entity {name: $name})-[r:RELATION]-(related:Entity)
                    RETURN related.name as name, 
                           related.type as type,
                           r.type as relation_type,
                           r.mention_count as mention_count
                    ORDER BY r.mention_count DESC
                    LIMIT 10
                    ''',
                    name=entity_name
                )
                
                related_entities = []
                for record in related_result:
                    related_entities.append({
                        'name': record['name'],
                        'type': record['type'],
                        'relation': record['relation_type'],
                        'mention_count': record['mention_count']
                    })
                
                logger.info(f'✅ Retrieved context for entity: {entity_name}')
                return {
                    'name': entity_name,
                    'type': entity['e']['type'],
                    'properties': json.loads(entity['e'].get('properties', '{}')),
                    'related_entities': related_entities
                }
        except Exception as e:
            logger.error(f'❌ Failed to get entity context: {str(e)}')
            return {}
    
    def graph_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        基于查询搜索相关图结构
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            相关实体和关系
        """
        try:
            # 提取查询中的实体
            query_entities = self.extract_entities(query)
            
            if not query_entities:
                return []
            
            driver = self._get_driver()
            results = []
            
            with driver.session() as session:
                for entity in query_entities[:3]:  # 最多使用前3个实体
                    result = session.run(
                        '''
                        MATCH (e:Entity {name: $name})-[r:RELATION]-(related:Entity)
                        RETURN e.name as entity_name,
                               e.type as entity_type,
                               collect({
                                   name: related.name,
                                   type: related.type,
                                   relation: r.type
                               }) as relations
                        LIMIT 1
                        ''',
                        name=entity['text']
                    )
                    
                    record = result.single()
                    if record:
                        results.append({
                            'entity': record['entity_name'],
                            'type': record['entity_type'],
                            'relations': record['relations']
                        })
            
            logger.info(f'✅ Graph search returned {len(results)} results')
            return results[:top_k]
        except Exception as e:
            logger.error(f'❌ Failed to perform graph search: {str(e)}')
            return []
    
    def get_graph_stats(self) -> Dict[str, Any]:
        """获取图谱统计信息"""
        try:
            driver = self._get_driver()
            with driver.session() as session:
                # 统计实体数量
                entity_count = session.run('MATCH (e:Entity) RETURN count(e) as count').single()['count']
                
                # 统计关系数量
                relation_count = session.run('MATCH ()-[r:RELATION]->() RETURN count(r) as count').single()['count']
                
                # 统计实体类型分布
                type_distribution = session.run('''
                    MATCH (e:Entity)
                    RETURN e.type as type, count(e) as count
                    ORDER BY count DESC
                    LIMIT 10
                ''')
                
                types = {}
                for record in type_distribution:
                    types[record['type']] = record['count']
                
                return {
                    'entity_count': entity_count,
                    'relation_count': relation_count,
                    'type_distribution': types
                }
        except Exception as e:
            logger.error(f'❌ Failed to get graph stats: {str(e)}')
            return {}

# 创建全局单例
_graph_service = None

def get_graph_service() -> GraphService:
    """获取图谱服务单例"""
    global _graph_service
    if _graph_service is None:
        _graph_service = GraphService()
    return _graph_service