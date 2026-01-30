"""
知识图谱构建器
负责从文本中提取实体和关系，构建知识图谱
"""
from typing import List, Dict, Any, Optional, Set, Tuple
import re
import json
import logging
from ...core.neo4j_client import neo4j_client
from ...core.config import settings

logger = logging.getLogger(__name__)


class GraphBuilder:
    """知识图谱构建器类"""
    
    def __init__(self):
        """初始化图谱构建器"""
        self.neo4j = neo4j_client
        
        # 实体识别模式（简单规则，实际应使用NER模型）
        self.entity_patterns = {
            'product': r'(产品|商品|服务)\s*[:：]?\s*([\u4e00-\u9fa5a-zA-Z0-9_]+)',
            'feature': r'(功能|特性|特点)\s*[:：]?\s*([\u4e00-\u9fa5a-zA-Z0-9_]+)',
            'problem': r'(问题|故障|错误)\s*[:：]?\s*([\u4e00-\u9fa5a-zA-Z0-9_]+)',
            'solution': r'(解决|处理|方法)\s*[:：]?\s*([\u4e00-\u9fa5a-zA-Z0-9_]+)',
        }
        
        # 关系识别模式
        self.relation_patterns = [
            (r'([\u4e00-\u9fa5a-zA-Z0-9_]+)\s*(包含|含有)\s*([\u4e00-\u9fa5a-zA-Z0-9_]+)', 'CONTAINS'),
            (r'([\u4e00-\u9fa5a-zA-Z0-9_]+)\s*(解决|处理)\s*([\u4e00-\u9fa5a-zA-Z0-9_]+)', 'SOLVES'),
            (r'([\u4e00-\u9fa5a-zA-Z0-9_]+)\s*(属于|是)\s*([\u4e00-\u9fa5a-zA-Z0-9_]+)', 'IS_A'),
            (r'([\u4e00-\u9fa5a-zA-Z0-9_]+)\s*(需要|依赖)\s*([\u4e00-\u9fa5a-zA-Z0-9_]+)', 'REQUIRES'),
        ]
    
    async def extract_entities(
        self,
        text: str,
        document_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        从文本中提取实体
        
        Args:
            text: 输入文本
            document_id: 文档ID
            
        Returns:
            实体列表
        """
        entities = []
        
        # 使用规则提取实体
        for entity_type, pattern in self.entity_patterns.items():
            matches = re.finditer(pattern, text)
            for match in matches:
                entity_name = match.group(2).strip()
                if len(entity_name) >= 2:  # 过滤太短的实体
                    entities.append({
                        'name': entity_name,
                        'type': entity_type,
                        'description': f"从文本中提取的{entity_type}实体",
                        'source_document_id': document_id
                    })
        
        # 提取关键词作为额外的实体
        keywords = self._extract_keywords(text)
        for keyword in keywords:
            entities.append({
                'name': keyword,
                'type': 'keyword',
                'description': '关键词实体',
                'source_document_id': document_id
            })
        
        # 去重
        unique_entities = self._deduplicate_entities(entities)
        
        logger.info(f"从文本中提取了 {len(unique_entities)} 个实体")
        return unique_entities
    
    def _extract_keywords(self, text: str, top_k: int = 10) -> List[str]:
        """提取关键词"""
        # 简单的词频统计（实际应使用TF-IDF或Rake等算法）
        words = re.findall(r'[\u4e00-\u9fa5a-zA-Z0-9_]{2,}', text)
        word_freq = {}
        
        for word in words:
            if word not in word_freq:
                word_freq[word] = 0
            word_freq[word] += 1
        
        # 过滤常见词
        stop_words = {'的', '是', '在', '和', '与', '或', '了', '等', '都', '很', '也', '就', '这', '那'}
        filtered_words = [(w, f) for w, f in word_freq.items() if w not in stop_words]
        
        # 按频率排序
        sorted_words = sorted(filtered_words, key=lambda x: x[1], reverse=True)
        
        return [word for word, _ in sorted_words[:top_k]]
    
    def _deduplicate_entities(
        self,
        entities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """去重实体"""
        seen = set()
        unique_entities = []
        
        for entity in entities:
            key = (entity['name'], entity['type'])
            if key not in seen:
                seen.add(key)
                unique_entities.append(entity)
        
        return unique_entities
    
    async def extract_relations(
        self,
        text: str,
        entities: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        从文本中提取关系
        
        Args:
            text: 输入文本
            entities: 已提取的实体列表
            
        Returns:
            关系列表
        """
        relations = []
        entity_names = {e['name'] for e in entities}
        
        # 使用规则提取关系
        for pattern, relation_type in self.relation_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                source = match.group(1).strip()
                target = match.group(3).strip()
                
                # 检查实体是否存在
                if source in entity_names and target in entity_names:
                    relations.append({
                        'source': source,
                        'target': target,
                        'type': relation_type,
                        'confidence': 0.8  # 规则匹配的置信度
                    })
        
        # 去重
        unique_relations = self._deduplicate_relations(relations)
        
        logger.info(f"从文本中提取了 {len(unique_relations)} 个关系")
        return unique_relations
    
    def _deduplicate_relations(
        self,
        relations: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """去重关系"""
        seen = set()
        unique_relations = []
        
        for relation in relations:
            key = (relation['source'], relation['target'], relation['type'])
            if key not in seen:
                seen.add(key)
                unique_relations.append(relation)
        
        return unique_relations
    
    async def build_graph_from_text(
        self,
        text: str,
        document_id: Optional[int] = None
    ) -> Dict[str, int]:
        """
        从文本构建知识图谱
        
        Args:
            text: 输入文本
            document_id: 文档ID
            
        Returns:
            构建统计信息
        """
        # 提取实体
        entities = await self.extract_entities(text, document_id)
        
        # 提取关系
        relations = await self.extract_relations(text, entities)
        
        # 添加到Neo4j
        stats = await self.add_to_graph(entities, relations)
        
        return stats
    
    async def add_to_graph(
        self,
        entities: List[Dict[str, Any]],
        relations: List[Dict[str, Any]]
    ) -> Dict[str, int]:
        """
        将实体和关系添加到图数据库
        
        Args:
            entities: 实体列表
            relations: 关系列表
            
        Returns:
            添加统计信息
        """
        added_nodes = 0
        added_edges = 0
        
        try:
            # 添加实体节点
            entity_ids = {}
            for entity in entities:
                node_id = f"{entity['name']}_{entity['type']}"
                
                # 检查节点是否已存在
                check_query = """
                MATCH (n {id: $node_id})
                RETURN n
                """
                existing = await self.neo4j.execute_query(
                    check_query,
                    {"node_id": node_id}
                )
                
                if not existing:
                    await self.neo4j.create_node(
                        label=entity['type'].upper(),
                        properties={
                            'id': node_id,
                            'name': entity['name'],
                            'description': entity.get('description', ''),
                            'source_document_id': entity.get('source_document_id')
                        }
                    )
                    added_nodes += 1
                
                entity_ids[entity['name']] = node_id
            
            # 添加关系
            for relation in relations:
                source_id = entity_ids.get(relation['source'])
                target_id = entity_ids.get(relation['target'])
                
                if source_id and target_id:
                    # 检查关系是否已存在
                    check_rel_query = """
                    MATCH (a {id: $source_id})-[r:{rel_type}]->(b {id: $target_id})
                    RETURN r
                    """.format(rel_type=relation['type'])
                    
                    existing_rel = await self.neo4j.execute_query(
                        check_rel_query,
                        {
                            "source_id": source_id,
                            "target_id": target_id
                        }
                    )
                    
                    if not existing_rel:
                        from_node = {'id': source_id}
                        to_node = {'id': target_id}
                        await self.neo4j.create_relationship(
                            from_node=from_node,
                            to_node=to_node,
                            relationship_type=relation['type'],
                            properties={
                                'confidence': relation.get('confidence', 0.8)
                            }
                        )
                        added_edges += 1
            
            logger.info(f"成功添加 {added_nodes} 个节点和 {added_edges} 条边到知识图谱")
            return {
                'nodes_added': added_nodes,
                'edges_added': added_edges,
                'total_nodes': len(entity_ids),
                'total_relations': len(relations)
            }
            
        except Exception as e:
            logger.error(f"添加到图数据库失败: {str(e)}")
            return {'nodes_added': 0, 'edges_added': 0}
    
    async def get_entity_context(
        self,
        entity_name: str,
        depth: int = 2
    ) -> Dict[str, Any]:
        """
        获取实体的上下文（邻居节点和关系）
        
        Args:
            entity_name: 实体名称
            depth: 深度
            
        Returns:
            上下文信息
        """
        try:
            # 查找实体
            query = """
            MATCH (n)
            WHERE n.name = $entity_name
            RETURN n
            LIMIT 1
            """
            result = await self.neo4j.execute_query(
                query,
                {"entity_name": entity_name}
            )
            
            if not result:
                return {}
            
            entity = result[0]['n']
            node_id = entity.get('id')
            
            # 获取邻居
            neighbors = await self.neo4j.get_node_neighbors(
                node_id=node_id,
                direction='both',
                depth=depth
            )
            
            return {
                'entity': entity,
                'neighbors': neighbors,
                'neighbor_count': len(neighbors)
            }
            
        except Exception as e:
            logger.error(f"获取实体上下文失败: {str(e)}")
            return {}
    
    async def find_related_entities(
        self,
        entity_names: List[str],
        max_hops: int = 2
    ) -> List[Dict[str, Any]]:
        """
        查找相关实体
        
        Args:
            entity_names: 实体名称列表
            max_hops: 最大跳数
            
        Returns:
            相关实体列表
        """
        try:
            # 构建查询
            query = """
            MATCH (start)
            WHERE start.name IN $entity_names
            MATCH (start)-[*1..{max_hops}]-(related)
            RETURN DISTINCT related.name AS name, related.type AS type
            LIMIT 50
            """.format(max_hops=max_hops)
            
            results = await self.neo4j.execute_query(
                query,
                {"entity_names": entity_names}
            )
            
            return results
            
        except Exception as e:
            logger.error(f"查找相关实体失败: {str(e)}")
            return []


# 创建全局图谱构建器实例
graph_builder = GraphBuilder()