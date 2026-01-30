from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
from core.graphrag.neo4j_manager import neo4j_manager
from core.graphrag.entity_extractor import entity_extractor
from loguru import logger

router = APIRouter()

@router.get('/entities')
async def get_entities(limit: int = 50):
    '''获取所有实体'''
    try:
        query = '''
        MATCH (n)
        RETURN n.name as name, n.type as type, labels(n) as labels
        LIMIT $limit
        '''
        
        results = neo4j_manager.execute_query(query, {'limit': limit})
        
        entities = []
        for result in results:
            entities.append({
                'name': result.get('name'),
                'type': result.get('type', 'Unknown'),
                'labels': result.get('labels', [])
            })
        
        return {
            'total': len(entities),
            'entities': entities
        }
        
    except Exception as e:
        logger.error(f'获取实体失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/entities/{entity_name}/related')
async def get_related_entities(
    entity_name: str,
    max_depth: int = 2
):
    '''获取相关实体'''
    try:
        results = await neo4j_manager.find_related_entities(
            entity_type='Entity',
            entity_name=entity_name,
            max_depth=max_depth
        )
        
        return {
            'entity': entity_name,
            'related_count': len(results),
            'relations': results
        }
        
    except Exception as e:
        logger.error(f'获取相关实体失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/graph')
async def get_graph_data(limit: int = 100):
    '''获取图数据（用于可视化）'''
    try:
        # 获取节点
        nodes_query = '''
        MATCH (n)
        RETURN n.name as id, n.name as label, n.type as type
        LIMIT $limit
        '''
        
        nodes_results = neo4j_manager.execute_query(nodes_query, {'limit': limit})
        
        nodes = []
        for result in nodes_results:
            nodes.append({
                'id': result.get('id'),
                'label': result.get('label'),
                'type': result.get('type', 'Unknown')
            })
        
        # 获取边
        edges_query = '''
        MATCH (a)-[r]->(b)
        RETURN a.name as source, b.name as target, type(r) as relationship
        LIMIT $limit
        '''
        
        edges_results = neo4j_manager.execute_query(edges_query, {'limit': limit})
        
        edges = []
        for result in edges_results:
            edges.append({
                'source': result.get('source'),
                'target': result.get('target'),
                'relationship': result.get('relationship', 'RELATED')
            })
        
        return {
            'nodes': nodes,
            'edges': edges,
            'stats': {
                'node_count': len(nodes),
                'edge_count': len(edges)
            }
        }
        
    except Exception as e:
        logger.error(f'获取图数据失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/search')
async def search_graph(query: str):
    '''在知识图谱中搜索'''
    try:
        # 搜索匹配的实体
        search_query = '''
        MATCH (n)
        WHERE n.name CONTAINS $query
        RETURN n.name as name, n.type as type, labels(n) as labels
        LIMIT 20
        '''
        
        results = neo4j_manager.execute_query(search_query, {'query': query})
        
        entities = []
        for result in results:
            entities.append({
                'name': result.get('name'),
                'type': result.get('type', 'Unknown'),
                'labels': result.get('labels', [])
            })
        
        return {
            'query': query,
            'results': entities,
            'count': len(entities)
        }
        
    except Exception as e:
        logger.error(f'搜索知识图谱失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/stats')
async def get_graph_stats():
    '''获取图谱统计信息'''
    try:
        # 节点数量
        node_count_query = 'MATCH (n) RETURN count(n) as count'
        node_results = neo4j_manager.execute_query(node_count_query)
        node_count = node_results[0]['count'] if node_results else 0
        
        # 边数量
        edge_count_query = 'MATCH ()-[r]->() RETURN count(r) as count'
        edge_results = neo4j_manager.execute_query(edge_count_query)
        edge_count = edge_results[0]['count'] if edge_results else 0
        
        # 实体类型分布
        type_query = '''
        MATCH (n)
        RETURN n.type as type, count(n) as count
        ORDER BY count DESC
        '''
        type_results = neo4j_manager.execute_query(type_query)
        
        type_distribution = [
            {'type': r['type'], 'count': r['count']}
            for r in type_results
        ]
        
        return {
            'node_count': node_count,
            'edge_count': edge_count,
            'type_distribution': type_distribution
        }
        
    except Exception as e:
        logger.error(f'获取图谱统计失败: {str(e)}')
        raise HTTPException(status_code=500, detail=str(e))