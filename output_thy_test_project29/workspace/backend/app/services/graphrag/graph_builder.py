from typing import List, Dict, Any, Optional, Tuple
from neo4j import GraphDatabase
from app.core.config import settings
from loguru import logger
import re
import json

class KnowledgeGraphBuilder:
    """知识图谱构建器 - 构建和管理知识图谱"""
    
    def __init__(self):
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        self._create_constraints()
    
    def close(self):
        """关闭数据库连接"""
        self.driver.close()
    
    def _create_constraints(self):
        """创建数据库约束"""
        with self.driver.session() as session:
            # 创建唯一性约束
            session.run('CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE')
            session.run('CREATE CONSTRAINT document_id IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE')
            logger.info('Neo4j约束创建完成')
    
    def extract_entities_and_relations(self, text: str) -> Tuple[List[Dict], List[Dict]]:
        """从文本中提取实体和关系"""
        entities = []
        relations = []
        
        # 简单的实体提取（实际应该使用NER模型）
        # 这里使用正则表达式进行简化提取
        entity_patterns = {
            'PRODUCT': r'(产品|软件|系统|平台|应用)\s*[：:]\s*([^\n,。.]+)',
            'FEATURE': r'(功能|特性|特点)\s*[：:]\s*([^\n,。.]+)',
            'PERSON': r'(开发者|作者|负责人)\s*[：:]\s*([^\n,。.]+)',
            'TECH': r'(技术|框架|语言)\s*[：:]\s*([^\n,。.]+)',
            'ORGANIZATION': r'(公司|团队|组织)\s*[：:]\s*([^\n,。.]+)',
        }
        
        entity_id = 0
        for entity_type, pattern in entity_patterns.items():
            matches = re.finditer(pattern, text)
            for match in matches:
                entity_name = match.group(2).strip()
                if entity_name:
                    entities.append({
                        'id': f'entity_{entity_id}',
                        'name': entity_name,
                        'type': entity_type,
                        'description': match.group(0)
                    })
                    entity_id += 1
        
        # 提取关系（基于共现和模式）
        for i, entity1 in enumerate(entities):
            for entity2 in entities[i+1:]:
                # 如果两个实体在同一句话中出现，创建关系
                entity1_pos = text.find(entity1['name'])
                entity2_pos = text.find(entity2['name'])
                
                if abs(entity1_pos - entity2_pos) < 100:  # 在100字符内
                    relations.append({
                        'source': entity1['id'],
                        'target': entity2['id'],
                        'type': 'RELATED_TO',
                        'weight': 1.0
                    })
        
        logger.info(f'提取到 {len(entities)} 个实体和 {len(relations)} 个关系')
        return entities, relations
    
    def add_document_graph(self, doc_id: str, text: str, metadata: Dict = None):
        """为文档创建知识图谱"""
        entities, relations = self.extract_entities_and_relations(text)
        
        with self.driver.session() as session:
            # 创建文档节点
            session.run(
                '''
                MERGE (d:Document {id: $doc_id})
                SET d.text = $text, d.metadata = $metadata, d.created_at = datetime()
                ''',
                doc_id=doc_id,
                text=text[:1000],  # 只存储部分文本
                metadata=json.dumps(metadata or {})
            )
            
            # 创建实体节点并连接到文档
            for entity in entities:
                session.run(
                    '''
                    MERGE (e:Entity {id: $id})
                    SET e.name = $name, e.type = $type, e.description = $description
                    WITH e
                    MATCH (d:Document {id: $doc_id})
                    MERGE (d)-[:HAS_ENTITY]->(e)
                    ''',
                    id=entity['id'],
                    name=entity['name'],
                    type=entity['type'],
                    description=entity.get('description', ''),
                    doc_id=doc_id
                )
            
            # 创建关系
            for relation in relations:
                session.run(
                    '''
                    MATCH (e1:Entity {id: $source})
                    MATCH (e2:Entity {id: $target})
                    MERGE (e1)-[r:RELATED_TO]->(e2)
                    SET r.weight = coalesce(r.weight, 0) + $weight
                    ''',
                    source=relation['source'],
                    target=relation['target'],
                    weight=relation['weight']
                )
            
            # 更新统计信息
            self._update_graph_stats(doc_id, len(entities), len(relations))
        
        logger.info(f'文档 {doc_id} 的知识图谱构建完成')
    
    def _update_graph_stats(self, doc_id: str, entity_count: int, relation_count: int):
        """更新图谱统计信息"""
        with self.driver.session() as session:
            session.run(
                '''
                MATCH (d:Document {id: $doc_id})
                SET d.entity_count = $entity_count, d.relation_count = $relation_count
                ''',
                doc_id=doc_id,
                entity_count=entity_count,
                relation_count=relation_count
            )
    
    def query_graph(self, query_text: str, max_depth: int = 2) -> List[Dict]:
        """查询知识图谱"""
        # 首先找到查询相关的实体
        entities = self._find_relevant_entities(query_text)
        
        if not entities:
            return []
        
        results = []
        with self.driver.session() as session:
            for entity in entities[:3]:  # 只查询前3个最相关实体
                # 执行图遍历查询
                graph_result = session.run(
                    '''
                    MATCH path = (e:Entity {name: $entity_name})-[:RELATED_TO*1..{max_depth}]-(related)
                    RETURN DISTINCT 
                        related.name as name,
                        related.type as type,
                        [r in relationships(path) | type(r)] as relations,
                        length(path) as distance
                    LIMIT 20
                    ''',
                    entity_name=entity['name'],
                    max_depth=max_depth
                )
                
                for record in graph_result:
                    results.append({
                        'entity': record['name'],
                        'type': record['type'],
                        'relations': record['relations'],
                        'distance': record['distance'],
                        'score': 1.0 / (record['distance'] + 1)
                    })
        
        # 去重并排序
        unique_results = {}
        for result in results:
            key = f"{result['entity']}_{result['type']}"
            if key not in unique_results or result['score'] > unique_results[key]['score']:
                unique_results[key] = result
        
        sorted_results = sorted(unique_results.values(), key=lambda x: x['score'], reverse=True)
        logger.info(f'图谱查询返回 {len(sorted_results)} 个结果')
        return sorted_results[:10]
    
    def _find_relevant_entities(self, query_text: str) -> List[Dict]:
        """查找与查询相关的实体"""
        with self.driver.session() as session:
            # 全文搜索实体
            result = session.run(
                '''
                MATCH (e:Entity)
                WHERE toLower(e.name) CONTAINS toLower($query) 
                   OR toLower(e.description) CONTAINS toLower($query)
                RETURN e.name as name, e.type as type, e.description as description
                LIMIT 5
                ''',
                query=query_text
            )
            
            entities = []
            for record in result:
                entities.append({
                    'name': record['name'],
                    'type': record['type'],
                    'description': record['description']
                })
            
            return entities
    
    def get_community_structure(self) -> List[Dict]:
        """获取知识图谱的社区结构（聚类）"""
        with self.driver.session() as session:
            result = session.run(
                '''
                CALL algo.louvain.stream({
                    nodeProjection: 'Entity',
                    relationshipProjection: {
                        RELATED_TO: {
                            type: 'RELATED_TO',
                            properties: ['weight']
                        }
                    }
                })
                YIELD nodeId, community
                MATCH (e:Entity)
                WHERE id(e) = nodeId
                RETURN community, collect(e.name) as members, count(*) as size
                ORDER BY size DESC
                LIMIT 10
                '''
            )
            
            communities = []
            for record in result:
                communities.append({
                    'community_id': record['community'],
                    'members': record['members'],
                    'size': record['size']
                })
            
            return communities

class GraphRAGRetriever:
    """GraphRAG检索器 - 结合知识图谱的检索"""
    
    def __init__(self):
        self.graph_builder = KnowledgeGraphBuilder()
    
    def retrieve(self, query: str, top_k: int = 5) -> List[Dict]:
        """使用知识图谱增强检索"""
        # 1. 从知识图谱中查询相关实体和关系
        graph_results = self.graph_builder.query_graph(query)
        
        # 2. 构建图谱上下文
        graph_context = self._build_graph_context(graph_results)
        
        # 3. 获取相关文档
        related_docs = self._get_related_documents(graph_results)
        
        results = []
        for doc in related_docs[:top_k]:
            results.append({
                'content': doc['content'],
                'source': 'knowledge_graph',
                'metadata': {
                    'graph_context': graph_context,
                    'entities': [r['entity'] for r in graph_results]
                },
                'score': doc.get('score', 0.8)
            })
        
        return results
    
    def _build_graph_context(self, graph_results: List[Dict]) -> str:
        """构建图谱上下文描述"""
        context_parts = []
        
        for result in graph_results:
            context_parts.append(
                f"{result['entity']} (类型: {result['type']})"
                f" - 关系: {', '.join(result['relations'])}"
            )
        
        return '\n'.join(context_parts)
    
    def _get_related_documents(self, graph_results: List[Dict]) -> List[Dict]:
        """获取与图谱实体相关的文档"""
        with self.graph_builder.driver.session() as session:
            entity_names = [r['entity'] for r in graph_results[:5]]
            
            if not entity_names:
                return []
            
            # 查询包含这些实体的文档
            result = session.run(
                '''
                MATCH (d:Document)-[:HAS_ENTITY]->(e:Entity)
                WHERE e.name IN $entity_names
                RETURN DISTINCT d.id as doc_id, d.text as text, d.metadata as metadata
                LIMIT 10
                ''',
                entity_names=entity_names
            )
            
            documents = []
            for record in result:
                documents.append({
                    'content': record['text'],
                    'doc_id': record['doc_id'],
                    'metadata': json.loads(record['metadata']) if record['metadata'] else {}
                })
            
            return documents
    
    def close(self):
        """关闭连接"""
        self.graph_builder.close()