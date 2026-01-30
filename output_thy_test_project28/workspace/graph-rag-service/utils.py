"""
GraphRAG服务工具函数
提供Neo4j连接管理、实体提取、图遍历等功能
"""

from neo4j import GraphDatabase
from sentence_transformers import SentenceTransformer
import spacy
import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import hashlib
import json
from config import settings

logger = logging.getLogger(__name__)

# 全局变量
_neo4j_driver = None
_embedding_model = None
_nlp_model = None


def get_neo4j_driver():
    """获取Neo4j驱动实例"""
    global _neo4j_driver
    if _neo4j_driver is None:
        _neo4j_driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        logger.info(f'Neo4j驱动已创建: {settings.NEO4J_URI}')
    return _neo4j_driver


def close_neo4j_driver():
    """关闭Neo4j驱动"""
    global _neo4j_driver
    if _neo4j_driver is not None:
        _neo4j_driver.close()
        _neo4j_driver = None
        logger.info('Neo4j驱动已关闭')


def get_embedding_model():
    """获取嵌入模型"""
    global _embedding_model
    if _embedding_model is None:
        logger.info(f'加载嵌入模型: {settings.ENTITY_EXTRACTION_MODEL}')
        _embedding_model = SentenceTransformer(settings.ENTITY_EXTRACTION_MODEL)
        logger.info('嵌入模型加载成功')
    return _embedding_model


def get_nlp_model():
    """获取NLP模型（用于实体提取）"""
    global _nlp_model
    if _nlp_model is None:
        try:
            # 尝试加载中文模型
            _nlp_model = spacy.load('zh_core_web_sm')
            logger.info('中文NLP模型加载成功')
        except OSError:
            try:
                # 如果中文模型不存在，加载英文模型
                _nlp_model = spacy.load('en_core_web_sm')
                logger.info('英文NLP模型加载成功')
            except OSError:
                logger.warning('NLP模型未找到，将使用简单的规则提取')
                _nlp_model = None
    return _nlp_model


def extract_entities_simple(text: str) -> List[Dict[str, Any]]:
    """
    简单的实体提取（基于规则）
    
    Args:
        text: 输入文本
        
    Returns:
        实体列表，每个实体包含name, type, confidence
    """
    entities = []
    
    # 简单规则：提取大写字母开头的词作为潜在实体
    words = text.split()
    for word in words:
        if len(word) > 2 and word[0].isupper():
            entities.append({
                'name': word,
                'type': 'UNKNOWN',
                'confidence': 0.5,
                'start': text.find(word),
                'end': text.find(word) + len(word)
            })
    
    return entities


def extract_entities_nlp(text: str) -> List[Dict[str, Any]]:
    """
    使用NLP模型提取实体
    
    Args:
        text: 输入文本
        
    Returns:
        实体列表
    """
    nlp = get_nlp_model()
    if nlp is None:
        return extract_entities_simple(text)
    
    doc = nlp(text)
    entities = []
    
    for ent in doc.ents:
        entities.append({
            'name': ent.text,
            'type': ent.label_,
            'confidence': 0.8,
            'start': ent.start_char,
            'end': ent.end_char
        })
    
    return entities


def extract_entities_llm(text: str) -> List[Dict[str, Any]]:
    """
    使用LLM提取实体（更准确但需要API调用）
    
    Args:
        text: 输入文本
        
    Returns:
        实体列表
    """
    # 这里可以集成OpenAI或其他LLM API
    # 为了简化，暂时返回NLP提取结果
    return extract_entities_nlp(text)


def compute_text_hash(text: str) -> str:
    """计算文本哈希"""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def create_neo4j_node(
    driver,
    label: str,
    name: str,
    properties: Optional[Dict[str, Any]] = None
) -> Optional[int]:
    """
    在Neo4j中创建节点
    
    Args:
        driver: Neo4j驱动
        label: 节点标签
        name: 节点名称
        properties: 节点属性
        
    Returns:
        节点ID
    """
    try:
        with driver.session() as session:
            props = properties or {}
            props['name'] = name
            
            # 检查节点是否已存在
            check_query = f"""
            MATCH (n:{label} {{name: $name}})
            RETURN id(n) as node_id
            LIMIT 1
            """
            result = session.run(check_query, name=name)
            record = result.single()
            if record:
                return record['node_id']
            
            # 创建新节点
            create_query = f"""
            CREATE (n:{label} $properties)
            RETURN id(n) as node_id
            """
            result = session.run(create_query, properties=props)
            record = result.single()
            
            if record:
                logger.info(f'创建节点: {label} - {name}')
                return record['node_id']
            
    except Exception as e:
        logger.error(f'创建节点失败: {e}')
    
    return None


def create_neo4j_relationship(
    driver,
    source_id: int,
    target_id: int,
    rel_type: str,
    properties: Optional[Dict[str, Any]] = None
) -> bool:
    """
    在Neo4j中创建关系
    
    Args:
        driver: Neo4j驱动
        source_id: 源节点ID
        target_id: 目标节点ID
        rel_type: 关系类型
        properties: 关系属性
        
    Returns:
        是否成功
    """
    try:
        with driver.session() as session:
            props = properties or {}
            props['created_at'] = datetime.now().isoformat()
            
            # 检查关系是否已存在
            check_query = """
            MATCH (a)-[r]->(b)
            WHERE id(a) = $source_id AND id(b) = $target_id AND type(r) = $rel_type
            RETURN r
            LIMIT 1
            """
            result = session.run(
                check_query,
                source_id=source_id,
                target_id=target_id,
                rel_type=rel_type
            )
            if result.single():
                return True
            
            # 创建新关系
            create_query = """
            MATCH (a), (b)
            WHERE id(a) = $source_id AND id(b) = $target_id
            CREATE (a)-[r:%s]->(b)
            SET r = $properties
            RETURN r
            """ % rel_type
            
            session.run(
                create_query,
                source_id=source_id,
                target_id=target_id,
                properties=props
            )
            
            logger.info(f'创建关系: {rel_type} ({source_id} -> {target_id})')
            return True
            
    except Exception as e:
        logger.error(f'创建关系失败: {e}')
    
    return False


def find_related_entities(
    driver,
    entity_name: str,
    max_depth: int = 2,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """
    查找相关实体（图遍历）
    
    Args:
        driver: Neo4j驱动
        entity_name: 实体名称
        max_depth: 最大遍历深度
        limit: 返回结果数量限制
        
    Returns:
        相关实体列表
    """
    try:
        with driver.session() as session:
            # 使用Cypher查询查找相关实体
            query = f"""
            MATCH (start {{name: $name}})
            CALL apoc.path.subgraphAll(start, {{
                maxLevel: {max_depth},
                limit: {limit}
            }})
            YIELD nodes, relationships
            RETURN nodes, relationships
            """
            
            # 如果没有apoc插件，使用标准Cypher
            standard_query = f"""
            MATCH path = (start {{name: $name}})-[*1..{max_depth}]-(related)
            RETURN related, 
                   [r in relationships(path) | type(r)] as rel_types,
                   length(path) as distance
            ORDER BY distance
            LIMIT {limit}
            """
            
            result = session.run(standard_query, name=entity_name)
            
            entities = []
            for record in result:
                node = record['related']
                entities.append({
                    'id': node.id,
                    'name': node.get('name', ''),
                    'labels': list(node.labels),
                    'properties': dict(node),
                    'distance': record['distance'],
                    'relationship_types': record['rel_types']
                })
            
            return entities
            
    except Exception as e:
        logger.error(f'查找相关实体失败: {e}')
        return []


def find_path_between_entities(
    driver,
    entity1: str,
    entity2: str,
    max_length: int = 5
) -> List[Dict[str, Any]]:
    """
    查找两个实体之间的路径
    
    Args:
        driver: Neo4j驱动
        entity1: 实体1名称
        entity2: 实体2名称
        max_length: 最大路径长度
        
    Returns:
        路径列表
    """
    try:
        with driver.session() as session:
            query = f"""
            MATCH path = shortestPath(
                (start {{name: $name1}})-[*1..{max_length}]-(end {{name: $name2}})
            )
            RETURN [node in nodes(path) | node.name] as nodes,
                   [rel in relationships(path) | type(rel)] as relationships,
                   length(path) as length
            ORDER BY length
            LIMIT 5
            """
            
            result = session.run(query, name1=entity1, name2=entity2)
            
            paths = []
            for record in result:
                paths.append({
                    'nodes': record['nodes'],
                    'relationships': record['relationships'],
                    'length': record['length']
                })
            
            return paths
            
    except Exception as e:
        logger.error(f'查找路径失败: {e}')
        return []


def search_graph_by_keyword(
    driver,
    keyword: str,
    entity_type: Optional[str] = None,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """
    通过关键词搜索图中的实体
    
    Args:
        driver: Neo4j驱动
        keyword: 关键词
        entity_type: 实体类型过滤（可选）
        limit: 返回结果数量限制
        
    Returns:
        匹配的实体列表
    """
    try:
        with driver.session() as session:
            if entity_type:
                query = f"""
                MATCH (n:{entity_type})
                WHERE n.name CONTAINS $keyword
                RETURN n
                LIMIT {limit}
                """
            else:
                query = f"""
                MATCH (n)
                WHERE n.name CONTAINS $keyword
                RETURN n
                LIMIT {limit}
                """
            
            result = session.run(query, keyword=keyword)
            
            entities = []
            for record in result:
                node = record['n']
                entities.append({
                    'id': node.id,
                    'name': node.get('name', ''),
                    'labels': list(node.labels),
                    'properties': dict(node)
                })
            
            return entities
            
    except Exception as e:
        logger.error(f'搜索图失败: {e}')
        return []


def get_entity_context(
    driver,
    entity_name: str,
    context_size: int = 3
) -> Dict[str, Any]:
    """
    获取实体的上下文信息
    
    Args:
        driver: Neo4j驱动
        entity_name: 实体名称
        context_size: 上下文大小（邻居数量）
        
    Returns:
        实体上下文信息
    """
    try:
        with driver.session() as session:
            query = f"""
            MATCH (n {{name: $name}})
            OPTIONAL MATCH (n)-[r]-(related)
            WITH n, collect({{
                entity: related.name,
                type: type(r),
                direction: CASE 
                    WHEN startNode(r) = n THEN 'outgoing'
                    ELSE 'incoming'
                END
            }})[0..{context_size}] as neighbors
            RETURN {{
                name: n.name,
                labels: labels(n),
                properties: properties(n),
                neighbors: neighbors
            }} as context
            """
            
            result = session.run(query, name=entity_name)
            record = result.single()
            
            if record:
                return record['context']
            
            return {}
            
    except Exception as e:
        logger.error(f'获取实体上下文失败: {e}')
        return {}


def format_graph_results(results: List[Dict]) -> Dict[str, Any]:
    """
    格式化图查询结果为前端可用的格式
    
    Args:
        results: 原始查询结果
        
    Returns:
        格式化后的结果（包含nodes和edges）
    """
    nodes = []
    edges = []
    node_ids = set()
    
    for result in results:
        # 添加节点
        if 'id' in result and result['id'] not in node_ids:
            nodes.append({
                'id': result['id'],
                'name': result.get('name', ''),
                'type': result.get('labels', ['Unknown'])[0],
                'properties': result.get('properties', {})
            })
            node_ids.add(result['id'])
        
        # 如果有关系信息，添加边
        if 'relationship_types' in result:
            for rel_type in result['relationship_types']:
                # 这里简化处理，实际需要更复杂的逻辑
                pass
    
    return {
        'nodes': nodes,
        'edges': edges,
        'total_nodes': len(nodes),
        'total_edges': len(edges)
    }