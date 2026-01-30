"""
GraphRAG基础服务 - 知识图谱构建与检索
"""
from typing import List, Dict, Any, Optional, Tuple
from neo4j import GraphDatabase
from ...core.config import settings
from ...core.database import neo4j_client
import json
import re


class GraphRAGService:
    """GraphRAG服务类"""
    
    def __init__(self):
        """初始化GraphRAG服务"""
        self.driver = neo4j_client.driver
        self._create_constraints()
    
    def _create_constraints(self):
        """创建数据库约束和索引"""
        constraints = [
            "CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE",
            "CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE",
            "CREATE INDEX entity_type IF NOT EXISTS FOR (e:Entity) ON (e.type)",
            "CREATE INDEX relation_type IF NOT EXISTS FOR ()-[r:RELATED]->() ON (r.type)"
        ]
        
        for constraint in constraints:
            try:
                self.execute_query(constraint)
            except Exception as e:
                print(f"创建约束可能已存在: {e}")
    
    def execute_query(self, query: str, parameters: dict = None) -> List[Dict]:
        """执行Cypher查询"""
        with self.driver.session() as session:
            result = session.run(query, parameters or {})
            return [record.data() for record in result]
    
    def execute_write(self, query: str, parameters: dict = None):
        """执行写入操作"""
        with self.driver.session() as session:
            result = session.run(query, parameters or {})
            return result.consume()
    
    def create_entity(
        self,
        entity_id: str,
        name: str,
        entity_type: str,
        description: str = None,
        properties: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        创建实体节点
        
        Args:
            entity_id: 实体唯一ID
            name: 实体名称
            entity_type: 实体类型
            description: 实体描述
            properties: 额外属性
            
        Returns:
            创建的实体信息
        """
        query = """
        MERGE (e:Entity {id: $entity_id})
        SET e.name = $name,
            e.type = $entity_type,
            e.description = $description,
            e.properties = $properties,
            e.updated_at = datetime()
        RETURN e
        """
        
        result = self.execute_query(query, {
            'entity_id': entity_id,
            'name': name,
            'entity_type': entity_type,
            'description': description,
            'properties': json.dumps(properties) if properties else None
        })
        
        return result[0] if result else None
    
    def create_relation(
        self,
        source_entity_id: str,
        target_entity_id: str,
        relation_type: str,
        properties: Dict[str, Any] = None,
        weight: float = 1.0
    ) -> Dict[str, Any]:
        """
        创建实体间的关系
        
        Args:
            source_entity_id: 源实体ID
            target_entity_id: 目标实体ID
            relation_type: 关系类型
            properties: 关系属性
            weight: 关系权重
            
        Returns:
            创建的关系信息
        """
        query = """
        MATCH (source:Entity {id: $source_id})
        MATCH (target:Entity {id: $target_id})
        MERGE (source)-[r:RELATED {type: $relation_type}]->(target)
        SET r.properties = $properties,
            r.weight = $weight,
            r.updated_at = datetime()
        RETURN source, r, target
        """
        
        result = self.execute_query(query, {
            'source_id': source_entity_id,
            'target_id': target_entity_id,
            'relation_type': relation_type,
            'properties': json.dumps(properties) if properties else None,
            'weight': weight
        })
        
        return result[0] if result else None
    
    def extract_entities_from_text(self, text: str) -> List[Dict[str, Any]]:
        """
        从文本中提取实体(简化版)
        实际应用中可使用NER模型
        
        Args:
            text: 输入文本
            
        Returns:
            提取的实体列表
        """
        entities = []
        
        # 简单的关键词提取规则(实际应该用NER模型)
        # 这里提供一个基础实现框架
        
        # 识别产品/服务
        product_patterns = [
            r'(产品|服务|系统|平台|应用)[\u4e00-\u9fa5a-zA-Z0-9_]{0,10}',
            r'[\u4e00-\u9fa5a-zA-Z0-9_]{2,20}(系统|平台|软件|工具)'
        ]
        
        # 识别问题/故障
        issue_patterns = [
            r'(错误|故障|问题|异常|bug)[\u4e00-\u9fa5a-zA-Z0-9_]{0,10}',
            r'[\u4e00-\u9fa5a-zA-Z0-9_]{2,20}(失败|无法|不能|错误)'
        ]
        
        # 识别解决方案
        solution_patterns = [
            r'(方法|步骤|方案|解决)[\u4e00-\u9fa5a-zA-Z0-9_]{0,10}',
            r'[\u4e00-\u9fa5a-zA-Z0-9_]{2,20}(配置|设置|安装|部署)'
        ]
        
        return entities
    
    def extract_relations_from_entities(
        self,
        entities: List[Dict[str, Any]],
        text: str
    ) -> List[Dict[str, Any]]:
        """
        从实体列表中提取关系
        
        Args:
            entities: 实体列表
            text: 输入文本
            
        Returns:
            关系列表
        """
        relations = []
        
        # 简化的关系提取规则
        for i, entity1 in enumerate(entities):
            for entity2 in entities[i+1:]:
                # 检查两个实体是否在文本中相邻
                pos1 = text.find(entity1['name'])
                pos2 = text.find(entity2['name'])
                
                if pos1 != -1 and pos2 != -1 and abs(pos1 - pos2) < 50:
                    # 尝试识别关系类型
                    relation_type = self._infer_relation_type(text, entity1, entity2)
                    if relation_type:
                        relations.append({
                            'source': entity1['id'],
                            'target': entity2['id'],
                            'type': relation_type,
                            'weight': 1.0
                        })
        
        return relations
    
    def _infer_relation_type(
        self,
        text: str,
        entity1: Dict,
        entity2: Dict
    ) -> Optional[str]:
        """推断两个实体之间的关系类型"""
        # 检查关键词来推断关系
        relation_keywords = {
            'CAUSES': ['导致', '引起', '造成', '原因是'],
            'SOLVES': ['解决', '修复', '处理', '解决方法'],
            'CONTAINS': ['包含', '有', '包括', '含有'],
            'REQUIRES': ['需要', '依赖', '要求', '必须'],
            'RELATED_TO': ['相关', '关联', '涉及', '关于']
        }
        
        segment = text[min(text.find(entity1['name']), text.find(entity2['name'])):
                     max(text.find(entity1['name']), text.find(entity2['name'])) + 20]
        
        for relation_type, keywords in relation_keywords.items():
            if any(keyword in segment for keyword in keywords):
                return relation_type
        
        return 'RELATED_TO'
    
    def build_knowledge_graph(
        self,
        documents: List[Dict[str, Any]],
        chunk_id: str = None
    ) -> Dict[str, int]:
        """
        构建知识图谱
        
        Args:
            documents: 文档列表,每项包含text和metadata
            chunk_id: 关联的知识块ID
            
        Returns:
            创建的实体和关系数量
        """
        entity_count = 0
        relation_count = 0
        
        for doc in documents:
            text = doc.get('text', '')
            metadata = doc.get('metadata', {})
            
            # 提取实体
            entities = self.extract_entities_from_text(text)
            
            # 创建实体节点
            entity_ids = []
            for entity_data in entities:
                entity = self.create_entity(
                    entity_id=entity_data['id'],
                    name=entity_data['name'],
                    entity_type=entity_data['type'],
                    description=entity_data.get('description'),
                    properties={
                        'source_chunk_id': chunk_id,
                        **metadata
                    }
                )
                if entity:
                    entity_count += 1
                    entity_ids.append(entity_data['id'])
            
            # 提取并创建关系
            relations = self.extract_relations_from_entities(entities, text)
            for rel_data in relations:
                relation = self.create_relation(
                    source_entity_id=rel_data['source'],
                    target_entity_id=rel_data['target'],
                    relation_type=rel_data['type'],
                    properties={'source_chunk_id': chunk_id},
                    weight=rel_data.get('weight', 1.0)
                )
                if relation:
                    relation_count += 1
        
        return {
            'entities_created': entity_count,
            'relations_created': relation_count
        }
    
    def graph_retrieval(
        self,
        query: str,
        top_k: int = 10,
        max_depth: int = 2
    ) -> List[Dict[str, Any]]:
        """
        基于图的检索
        
        Args:
            query: 查询文本
            top_k: 返回前K个结果
            max_depth: 最大遍历深度
            
        Returns:
            检索到的子图
        """
        # 首先找到匹配查询的实体
        entity_match_query = """
        MATCH (e:Entity)
        WHERE e.name CONTAINS $query OR e.description CONTAINS $query
        RETURN e
        LIMIT $top_k
        """
        
        matched_entities = self.execute_query(entity_match_query, {
            'query': query,
            'top_k': top_k
        })
        
        if not matched_entities:
            return []
        
        # 获取这些实体的邻居和关系
        entity_ids = [e['e']['id'] for e in matched_entities]
        
        subgraph_query = """
        MATCH (e:Entity)-[r:RELATED]-(neighbor:Entity)
        WHERE e.id IN $entity_ids
        RETURN e, r, neighbor
        LIMIT 100
        """
        
        subgraph = self.execute_query(subgraph_query, {
            'entity_ids': entity_ids
        })
        
        return subgraph
    
    def graph_rag_query(
        self,
        query: str,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """
        GraphRAG查询 - 结合图结构信息和RAG
        
        Args:
            query: 查询文本
            top_k: 返回前K个结果
            
        Returns:
            查询结果
        """
        # 1. 图检索
        subgraph = self.graph_retrieval(query, top_k=top_k)
        
        # 2. 构建上下文
        context_parts = []
        for record in subgraph:
            entity = record.get('e', {})
            relation = record.get('r', {})
            neighbor = record.get('neighbor', {})
            
            context_part = f"{entity.get('name', '')} - {relation.get('type', '')} - {neighbor.get('name', '')}"
            if entity.get('description'):
                context_part += f" ({entity['description']})"
            context_parts.append(context_part)
        
        graph_context = '\n'.join(context_parts)
        
        return {
            'graph_context': graph_context,
            'subgraph': subgraph,
            'context_count': len(context_parts)
        }
    
    def get_entity_neighbors(
        self,
        entity_id: str,
        depth: int = 1
    ) -> List[Dict[str, Any]]:
        """
        获取实体的邻居节点
        
        Args:
            entity_id: 实体ID
            depth: 遍历深度
            
        Returns:
            邻居节点和关系
        """
        query = f"""
        MATCH path = (e:Entity {{id: $entity_id}})-[*1..{depth}]-(neighbor:Entity)
        RETURN relationships(path) as relations, nodes(path) as entities
        """
        
        result = self.execute_query(query, {'entity_id': entity_id})
        return result
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取图谱统计信息"""
        stats_queries = {
            'total_entities': 'MATCH (e:Entity) RETURN count(e) as count',
            'total_relations': 'MATCH ()-[r:RELATED]->() RETURN count(r) as count',
            'entity_types': 'MATCH (e:Entity) RETURN DISTINCT e.type as type, count(e) as count',
            'relation_types': 'MATCH ()-[r:RELATED]->() RETURN DISTINCT r.type as type, count(r) as count'
        }
        
        stats = {}
        for key, query in stats_queries.items():
            result = self.execute_query(query)
            stats[key] = result
        
        return stats
    
    def clear_all(self) -> bool:
        """清空所有数据"""
        query = "MATCH (n) DETACH DELETE n"
        try:
            self.execute_write(query)
            return True
        except Exception as e:
            print(f"清空图谱失败: {e}")
            return False


# 创建全局GraphRAG服务实例
graphrag_service = GraphRAGService()