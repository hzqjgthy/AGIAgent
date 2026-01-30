from typing import List, Dict, Optional, Tuple
from neo4j import GraphDatabase
from loguru import logger
import re
from app.core.config import settings

class GraphRAGService:
    """图RAG服务 - 基于Neo4j的知识图谱"""
    
    def __init__(self):
        self.driver = None
        self._initialize()
    
    def _initialize(self):
        """初始化Neo4j连接"""
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            
            # 测试连接
            with self.driver.session() as session:
                session.run('RETURN 1')
            
            # 创建索引和约束
            self._create_constraints()
            
            logger.info('Graph RAG服务初始化成功')
        except Exception as e:
            logger.error(f'Graph RAG服务初始化失败: {str(e)}')
            raise
    
    def close(self):
        """关闭连接"""
        if self.driver:
            self.driver.close()
    
    def _create_constraints(self):
        """创建数据库约束"""
        with self.driver.session() as session:
            # 创建唯一性约束
            constraints = [
                'CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE',
                'CREATE CONSTRAINT doc_id IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE'
            ]
            for constraint in constraints:
                try:
                    session.run(constraint)
                except Exception as e:
                    logger.warning(f'创建约束失败（可能已存在）: {str(e)}')
    
    def add_document(self, doc_id: str, content: str, metadata: Dict = None) -> bool:
        """
        添加文档到知识图谱
        
        Args:
            doc_id: 文档ID
            content: 文档内容
            metadata: 元数据
            
        Returns:
            是否添加成功
        """
        try:
            with self.driver.session() as session:
                # 创建文档节点
                session.run(
                    '''
                    MERGE (d:Document {id: $doc_id})
                    SET d.content = $content, d.metadata = $metadata, d.created_at = datetime()
                    ''',
                    doc_id=doc_id,
                    content=content,
                    metadata=metadata or {}
                )
                
                # 提取实体和关系
                entities_relations = self._extract_entities_and_relations(content)
                
                # 创建实体节点和关系
                for item in entities_relations:
                    self._create_entity_and_relation(session, doc_id, item)
                
                logger.info(f'成功添加文档到知识图谱: {doc_id}')
                return True
                
        except Exception as e:
            logger.error(f'添加文档到知识图谱失败: {str(e)}')
            return False
    
    def _extract_entities_and_relations(self, text: str) -> List[Dict]:
        """
        从文本中提取实体和关系（简化版）
        
        在实际应用中，这里应该使用NER模型提取实体和关系
        """
        entities_relations = []
        
        # 简化版：提取关键词作为实体
        # 实际项目中应该使用spaCy、NLTK或专门的NER模型
        
        # 提取常见的客服相关实体模式
        patterns = [
            (r'(产品|服务)[\s]*(名称|叫|是)[\s]*([\u4e00-\u9fa5\w]+)', 'PRODUCT', 'product_name'),
            (r'(问题|故障)[\s]*(是|为)[\s]*([\u4e00-\u9fa5\w]+)', 'ISSUE', 'issue_name'),
            (r'(解决|处理)[\s]*(方案|方法)[\s]*(是|为)[\s]*([\u4e00-\u9fa5\w]+)', 'SOLUTION', 'solution_name'),
            (r'(价格|费用)[\s]*(是|为)[\s]*([\u4e00-\u9fa5\w]+)', 'PRICE', 'price_value'),
        ]
        
        for pattern, entity_type, attr_name in patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                entity_name = match.group(3)
                entities_relations.append({
                    'type': entity_type,
                    'name': entity_name,
                    'context': match.group(0)
                })
        
        return entities_relations
    
    def _create_entity_and_relation(self, session, doc_id: str, entity_data: Dict):
        """创建实体节点和与文档的关系"""
        entity_id = f'{entity_data["type"]}_{entity_data["name"]}'
        
        session.run(
            '''
            MERGE (e:Entity {id: $entity_id})
            SET e.type = $entity_type, e.name = $entity_name, e.context = $context
            WITH e
            MATCH (d:Document {id: $doc_id})
            MERGE (d)-[:MENTIONS]->(e)
            ''',
            entity_id=entity_id,
            entity_type=entity_data['type'],
            entity_name=entity_data['name'],
            context=entity_data.get('context', ''),
            doc_id=doc_id
        )
    
    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        知识图谱搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            搜索结果列表
        """
        try:
            with self.driver.session() as session:
                # 多种搜索策略
                
                # 1. 精确匹配实体名称
                exact_match_query = '''
                MATCH (d:Document)-[:MENTIONS]->(e:Entity)
                WHERE e.name CONTAINS $query
                RETURN d.content as content, d.id as doc_id, e.name as entity_name, 
                       e.type as entity_type, 1.0 as score
                LIMIT $top_k
                '''
                
                # 2. 相似文档推荐（通过共同实体）
                similarity_query = '''
                MATCH (d1:Document)-[:MENTIONS]->(e:Entity)<-[:MENTIONS]-(d2:Document)
                WHERE d1.id CONTAINS $query
                RETURN d2.content as content, d2.id as doc_id, 
                       count(e) as common_entities, 0.8 as score
                ORDER BY common_entities DESC
                LIMIT $top_k
                '''
                
                # 3. 全文搜索（Neo4j全文索引）
                fulltext_query = '''
                CALL db.index.fulltext.queryNodes('documentContent', $query) 
                YIELD node, score
                RETURN node.content as content, node.id as doc_id, score
                LIMIT $top_k
                '''
                
                results = []
                
                # 尝试精确匹配
                exact_results = session.run(exact_match_query, query=query, top_k=top_k)
                for record in exact_results:
                    results.append({
                        'content': record['content'],
                        'score': record['score'],
                        'doc_id': record['doc_id'],
                        'entity_name': record['entity_name'],
                        'entity_type': record['entity_type'],
                        'search_type': 'exact_match'
                    })
                
                # 如果结果不足，尝试相似性搜索
                if len(results) < top_k:
                    similar_results = session.run(similarity_query, query=query, top_k=top_k)
                    for record in similar_results:
                        if len(results) >= top_k:
                            break
                        results.append({
                            'content': record['content'],
                            'score': record['score'],
                            'doc_id': record['doc_id'],
                            'search_type': 'similarity'
                        })
                
                logger.info(f'知识图谱搜索完成，返回 {len(results)} 个结果')
                return results
                
        except Exception as e:
            logger.error(f'知识图谱搜索失败: {str(e)}')
            return []
    
    def get_entity_graph(self, entity_name: str) -> Dict:
        """
        获取实体的关系图
        
        Args:
            entity_name: 实体名称
            
        Returns:
            关系图数据
        """
        try:
            with self.driver.session() as session:
                query = '''
                MATCH (e:Entity {name: $entity_name})-[r]-(related)
                RETURN e, r, related, labels(related) as types
                '''
                
                nodes = []
                edges = []
                
                results = session.run(query, entity_name=entity_name)
                for record in results:
                    entity = record['e']
                    related = record['related']
                    relationship = record['r']
                    
                    # 添加节点
                    nodes.append({
                        'id': entity.element_id,
                        'label': entity['name'],
                        'type': entity.get('type', 'Entity')
                    })
                    
                    if related:
                        nodes.append({
                            'id': related.element_id,
                            'label': related.get('name', related.get('id', '')),
                            'type': record['types'][0] if record['types'] else 'Unknown'
                        })
                        
                        # 添加边
                        edges.append({
                            'from': entity.element_id,
                            'to': related.element_id,
                            'label': type(relationship).__name__
                        })
                
                return {
                    'nodes': nodes,
                    'edges': edges
                }
                
        except Exception as e:
            logger.error(f'获取实体关系图失败: {str(e)}')
            return {'nodes': [], 'edges': []}
    
    def delete_document(self, doc_id: str) -> bool:
        """
        从知识图谱删除文档
        
        Args:
            doc_id: 文档ID
            
        Returns:
            是否删除成功
        """
        try:
            with self.driver.session() as session:
                session.run(
                    '''
                    MATCH (d:Document {id: $doc_id})
                    DETACH DELETE d
                    ''',
                    doc_id=doc_id
                )
                
                logger.info(f'成功从知识图谱删除文档: {doc_id}')
                return True
                
        except Exception as e:
            logger.error(f'从知识图谱删除文档失败: {str(e)}')
            return False
    
    def get_statistics(self) -> Dict:
        """获取知识图谱统计信息"""
        try:
            with self.driver.session() as session:
                stats = {}
                
                # 文档数量
                result = session.run('MATCH (d:Document) RETURN count(d) as count')
                stats['document_count'] = result.single()['count']
                
                # 实体数量
                result = session.run('MATCH (e:Entity) RETURN count(e) as count')
                stats['entity_count'] = result.single()['count']
                
                # 关系数量
                result = session.run('MATCH ()-[r]->() RETURN count(r) as count')
                stats['relationship_count'] = result.single()['count']
                
                # 实体类型分布
                result = session.run('MATCH (e:Entity) RETURN e.type as type, count(e) as count')
                stats['entity_types'] = {record['type']: record['count'] for record in result}
                
                return stats
                
        except Exception as e:
            logger.error(f'获取统计信息失败: {str(e)}')
            return {}
    
    def create_fulltext_index(self):
        """创建全文索引"""
        try:
            with self.driver.session() as session:
                session.run(
                    '''
                    CALL db.index.fulltext.createNodeIndex(
                        'documentContent', 
                        ['Document'], 
                        ['content']
                    )
                    '''
                )
                logger.info('全文索引创建成功')
        except Exception as e:
            logger.warning(f'全文索引创建失败（可能已存在）: {str(e)}')

# 创建全局实例
graph_rag_service = GraphRAGService()