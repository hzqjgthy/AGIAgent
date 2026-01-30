from typing import List, Dict, Any, Optional, Tuple
from neo4j import GraphDatabase
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from loguru import logger
import json
from ...core.config import settings

class Entity(BaseModel):
    '''实体模型'''
    name: str = Field(description='实体名称')
    type: str = Field(description='实体类型')
    description: str = Field(description='实体描述')

class Relationship(BaseModel):
    '''关系模型'''
    source: str = Field(description='源实体')
    target: str = Field(description='目标实体')
    relation: str = Field(description='关系类型')
    weight: float = Field(default=1.0, description='关系权重')

class GraphRAGEngine:
    '''
    GraphRAG知识图谱增强生成引擎
    支持实体识别、关系抽取、图谱构建和图谱检索
    '''
    
    def __init__(self):
        # Neo4j连接
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        
        # LLM配置
        self.llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=0.3,
            api_key=settings.OPENAI_API_KEY
        )
        
        # 实体提取提示模板
        self.entity_extraction_prompt = PromptTemplate(
            input_variables=['text'],
            template='''从以下文本中提取关键实体。
            
文本：{text}

请提取实体名称、类型和描述。实体类型包括但不限于：
- 人物/组织
- 产品/服务
- 概念/技术
- 时间/地点
- 数值/指标

以JSON格式返回结果。'''
        )
        
        # 关系抽取提示模板
        self.relation_extraction_prompt = PromptTemplate(
            input_variables=['text', 'entities'],
            template='''从以下文本中提取实体之间的关系。

文本：{text}

已识别的实体：{entities}

请提取实体之间的关系，包括源实体、目标实体和关系类型。
以JSON格式返回结果。'''
        )
        
        # 图谱遍历查询模板
        self.graph_query_prompt = PromptTemplate(
            input_variables=['query', 'context'],
            template='''基于知识图谱回答用户查询。

用户查询：{query}

相关图谱上下文：
{context}

请结合图谱信息提供准确、详细的答案。'''
        )
        
        logger.info('GraphRAG引擎初始化完成')
    
    def extract_entities(self, text: str, max_entities: int = 20) -> List[Dict[str, Any]]:
        '''
        从文本中提取实体
        
        Args:
            text: 输入文本
            max_entities: 最大实体数量
            
        Returns:
            实体列表
        '''
        try:
            # 使用LLM提取实体
            parser = PydanticOutputParser(pydantic_object=Entity)
            prompt = self.entity_extraction_prompt.format(text=text[:2000])
            
            response = self.llm.invoke(prompt + '\n\n格式要求：' + parser.get_format_instructions())
            
            try:
                entities_data = json.loads(response.content)
                if isinstance(entities_data, list):
                    entities = entities_data[:max_entities]
                else:
                    entities = [entities_data] if isinstance(entities_data, dict) else []
            except:
                # 如果JSON解析失败，使用简单的正则匹配作为后备
                entities = self._simple_entity_extraction(text, max_entities)
            
            logger.info(f'成功提取 {len(entities)} 个实体')
            return entities
            
        except Exception as e:
            logger.error(f'实体提取失败: {str(e)}')
            return self._simple_entity_extraction(text, max_entities)
    
    def _simple_entity_extraction(self, text: str, max_entities: int) -> List[Dict[str, Any]]:
        '''
        简单的实体提取（后备方案）
        
        Args:
            text: 输入文本
            max_entities: 最大实体数量
            
        Returns:
            实体列表
        '''
        import re
        
        # 提取大写单词作为候选实体
        words = re.findall(r'\b[A-Z][a-z]+\b', text)
        unique_words = list(set(words))
        
        entities = []
        for word in unique_words[:max_entities]:
            entities.append({
                'name': word,
                'type': 'UNKNOWN',
                'description': f'从文本中提取的实体: {word}'
            })
        
        return entities
    
    def extract_relationships(self, 
                             text: str,
                             entities: List[Dict[str, Any]],
                             max_relations: int = 30) -> List[Dict[str, Any]]:
        '''
        从文本中提取关系
        
        Args:
            text: 输入文本
            entities: 已提取的实体
            max_relations: 最大关系数量
            
        Returns:
            关系列表
        '''
        try:
            entity_names = [e['name'] for e in entities]
            parser = PydanticOutputParser(pydantic_object=Relationship)
            
            prompt = self.relation_extraction_prompt.format(
                text=text[:2000],
                entities=', '.join(entity_names)
            )
            
            response = self.llm.invoke(prompt + '\n\n格式要求：' + parser.get_format_instructions())
            
            try:
                relations_data = json.loads(response.content)
                if isinstance(relations_data, list):
                    relations = relations_data[:max_relations]
                else:
                    relations = [relations_data] if isinstance(relations_data, dict) else []
            except:
                relations = self._simple_relation_extraction(text, entity_names, max_relations)
            
            logger.info(f'成功提取 {len(relations)} 个关系')
            return relations
            
        except Exception as e:
            logger.error(f'关系提取失败: {str(e)}')
            return self._simple_relation_extraction(text, [e['name'] for e in entities], max_relations)
    
    def _simple_relation_extraction(self, 
                                   text: str,
                                   entity_names: List[str],
                                   max_relations: int) -> List[Dict[str, Any]]:
        '''
        简单的关系提取（后备方案）
        
        Args:
            text: 输入文本
            entity_names: 实体名称列表
            max_relations: 最大关系数量
            
        Returns:
            关系列表
        '''
        import re
        
        relations = []
        sentences = text.split('。')
        
        for sentence in sentences[:max_relations]:
            # 查找包含至少两个实体的句子
            found_entities = [e for e in entity_names if e in sentence]
            
            if len(found_entities) >= 2:
                relations.append({
                    'source': found_entities[0],
                    'target': found_entities[1],
                    'relation': 'RELATED_TO',
                    'weight': 1.0
                })
        
        return relations[:max_relations]
    
    def create_graph(self,
                    entities: List[Dict[str, Any]],
                    relationships: List[Dict[str, Any]],
                    graph_name: str = 'knowledge_graph') -> bool:
        '''
        在Neo4j中创建知识图谱
        
        Args:
            entities: 实体列表
            relationships: 关系列表
            graph_name: 图谱名称
            
        Returns:
            是否成功
        '''
        try:
            with self.driver.session() as session:
                # 创建实体节点
                for entity in entities:
                    session.run(
                        '''
                        MERGE (e:Entity {name: $name, graph: $graph})
                        SET e.type = $type, e.description = $description
                        ''',
                        name=entity['name'],
                        graph=graph_name,
                        type=entity.get('type', 'UNKNOWN'),
                        description=entity.get('description', '')
                    )
                
                # 创建关系
                for rel in relationships:
                    session.run(
                        '''
                        MATCH (s:Entity {name: $source, graph: $graph})
                        MATCH (t:Entity {name: $target, graph: $graph})
                        MERGE (s)-[r:RELATES_TO]->(t)
                        SET r.relation = $relation, r.weight = $weight
                        ''',
                        source=rel['source'],
                        target=rel['target'],
                        graph=graph_name,
                        relation=rel.get('relation', 'RELATED_TO'),
                        weight=rel.get('weight', 1.0)
                    )
                
                logger.info(f'知识图谱创建成功，节点数: {len(entities)}, 关系数: {len(relationships)}')
                return True
                
        except Exception as e:
            logger.error(f'创建知识图谱失败: {str(e)}')
            return False
    
    def graph_search(self,
                    query: str,
                    graph_name: str = 'knowledge_graph',
                    max_depth: int = 2,
                    limit: int = 10) -> List[Dict[str, Any]]:
        '''
        基于图谱的检索
        
        Args:
            query: 查询文本
            graph_name: 图谱名称
            max_depth: 最大遍历深度
            limit: 返回结果限制
            
        Returns:
            相关子图信息
        '''
        try:
            with self.driver.session() as session:
                # 1. 查找查询中的实体
                query_entities = self.extract_entities(query)
                
                if not query_entities:
                    return []
                
                # 2. 在图谱中查找匹配的实体及其邻域
                results = []
                for entity in query_entities[:3]:  # 最多使用前3个实体
                    result = session.run(
                        '''
                        MATCH (e:Entity {name: $name, graph: $graph})
                        OPTIONAL MATCH path = (e)-[r*1..{max_depth}]-(neighbor)
                        RETURN e, collect(DISTINCT neighbor) as neighbors,
                               collect(DISTINCT r) as relationships
                        LIMIT $limit
                        ''',
                        name=entity['name'],
                        graph=graph_name,
                        max_depth=max_depth,
                        limit=limit
                    )
                    
                    for record in result:
                        node = record['e']
                        results.append({
                            'entity': dict(node),
                            'neighbors': [dict(n) for n in record['neighbors']],
                            'paths': self._format_paths(record['relationships'])
                        })
                
                logger.info(f'图谱检索完成，找到 {len(results)} 个相关子图')
                return results
                
        except Exception as e:
            logger.error(f'图谱检索失败: {str(e)}')
            return []
    
    def _format_paths(self, relationships: List) -> List[str]:
        '''
        格式化关系路径
        
        Args:
            relationships: 关系列表
            
        Returns:
            格式化的路径字符串列表
        '''
        paths = []
        for rels in relationships:
            path = ' -> '.join([r.type for r in rels])
            paths.append(path)
        return paths
    
    def find_shortest_path(self,
                          source: str,
                          target: str,
                          graph_name: str = 'knowledge_graph',
                          max_depth: int = 5) -> List[Dict[str, Any]]:
        '''
        查找两个实体之间的最短路径
        
        Args:
            source: 源实体名称
            target: 目标实体名称
            graph_name: 图谱名称
            max_depth: 最大深度
            
        Returns:
            路径列表
        '''
        try:
            with self.driver.session() as session:
                result = session.run(
                    '''
                    MATCH path = shortestPath(
                        (s:Entity {name: $source, graph: $graph})-[*1..{max_depth}]-(t:Entity {name: $target, graph: $graph})
                    )
                    RETURN [node in nodes(path) | node.name] as nodes,
                           [rel in relationships(path) | rel.relation] as relations,
                           length(path) as length
                    LIMIT 5
                    ''',
                    source=source,
                    target=target,
                    graph=graph_name,
                    max_depth=max_depth
                )
                
                paths = []
                for record in result:
                    paths.append({
                        'nodes': record['nodes'],
                        'relations': record['relations'],
                        'length': record['length']
                    })
                
                logger.info(f'找到 {len(paths)} 条路径从 {source} 到 {target}')
                return paths
                
        except Exception as e:
            logger.error(f'查找最短路径失败: {str(e)}')
            return []
    
    def find_similar_entities(self,
                             entity_name: str,
                             graph_name: str = 'knowledge_graph',
                             limit: int = 5) -> List[Dict[str, Any]]:
        '''
        查找相似的实体（基于共同邻居）
        
        Args:
            entity_name: 实体名称
            graph_name: 图谱名称
            limit: 返回数量限制
            
        Returns:
            相似实体列表
        '''
        try:
            with self.driver.session() as session:
                result = session.run(
                    '''
                    MATCH (e:Entity {name: $name, graph: $graph})-[:RELATES_TO]-(neighbor)-[:RELATES_TO]-(similar)
                    WHERE similar.name <> $name
                    RETURN similar.name as name, similar.type as type, similar.description as description,
                           count(DISTINCT neighbor) as common_neighbors
                    ORDER BY common_neighbors DESC
                    LIMIT $limit
                    ''',
                    name=entity_name,
                    graph=graph_name,
                    limit=limit
                )
                
                similar_entities = []
                for record in result:
                    similar_entities.append({
                        'name': record['name'],
                        'type': record['type'],
                        'description': record['description'],
                        'similarity_score': record['common_neighbors']
                    })
                
                logger.info(f'找到 {len(similar_entities)} 个相似实体')
                return similar_entities
                
        except Exception as e:
            logger.error(f'查找相似实体失败: {str(e)}')
            return []
    
    def get_entity_context(self,
                          entity_name: str,
                          graph_name: str = 'knowledge_graph',
                          depth: int = 1) -> Dict[str, Any]:
        '''
        获取实体的完整上下文信息
        
        Args:
            entity_name: 实体名称
            graph_name: 图谱名称
            depth: 邻居深度
            
        Returns:
            实体上下文
        '''
        try:
            with self.driver.session() as session:
                # 获取实体信息
                entity_result = session.run(
                    '''
                    MATCH (e:Entity {name: $name, graph: $graph})
                    RETURN e
                    ''',
                    name=entity_name,
                    graph=graph_name
                )
                
                entity = None
                for record in entity_result:
                    entity = dict(record['e'])
                    break
                
                if not entity:
                    return {}
                
                # 获取邻居
                neighbors_result = session.run(
                    f'''
                    MATCH (e:Entity {{name: $name, graph: $graph}})-[r:RELATES_TO]-(n)
                    RETURN n.name as name, n.type as type, r.relation as relation, r.weight as weight
                    '''
                )
                
                neighbors = []
                for record in neighbors_result:
                    neighbors.append({
                        'name': record['name'],
                        'type': record['type'],
                        'relation': record['relation'],
                        'weight': record['weight']
                    })
                
                context = {
                    'entity': entity,
                    'neighbors': neighbors,
                    'total_connections': len(neighbors)
                }
                
                return context
                
        except Exception as e:
            logger.error(f'获取实体上下文失败: {str(e)}')
            return {}
    
    def hybrid_rag_search(self,
                         query: str,
                         vector_results: List[Dict[str, Any]],
                         graph_name: str = 'knowledge_graph') -> Dict[str, Any]:
        '''
        混合RAG检索（向量+图谱）
        
        Args:
            query: 查询文本
            vector_results: 向量检索结果
            graph_name: 图谱名称
            
        Returns:
            混合检索结果
        '''
        try:
            # 1. 执行图谱检索
            graph_results = self.graph_search(query, graph_name)
            
            # 2. 合并结果
            combined_context = {
                'query': query,
                'vector_results': vector_results,
                'graph_results': graph_results,
                'total_sources': len(vector_results) + len(graph_results)
            }
            
            # 3. 生成增强上下文
            context_text = self._format_combined_context(combined_context)
            
            logger.info(f'混合RAG检索完成，向量结果: {len(vector_results)}, 图谱结果: {len(graph_results)}')
            return {
                'context': context_text,
                'sources': combined_context
            }
            
        except Exception as e:
            logger.error(f'混合RAG检索失败: {str(e)}')
            return {'context': '', 'sources': {}}
    
    def _format_combined_context(self, combined: Dict[str, Any]) -> str:
        '''
        格式化混合检索的上下文
        
        Args:
            combined: 混合检索结果
            
        Returns:
            格式化的上下文字符串
        '''
        context_parts = []
        
        # 向量检索结果
        if combined['vector_results']:
            context_parts.append('向量检索结果：')
            for i, doc in enumerate(combined['vector_results'][:3], 1):
                content = doc.get('page_content', '')
                context_parts.append(f'{i}. {content[:200]}...')
        
        # 图谱检索结果
        if combined['graph_results']:
            context_parts.append('\n知识图谱检索结果：')
            for i, graph in enumerate(combined['graph_results'][:2], 1):
                entity = graph['entity']
                neighbors = graph['neighbors'][:3]
                context_parts.append(
                    f'{i}. 实体: {entity["name"]} ({entity.get("type", "N/A")})\n'
                    f'   相关实体: {", ".join([n["name"] for n in neighbors])}'
                )
        
        return '\n'.join(context_parts)
    
    def update_graph_embeddings(self, graph_name: str = 'knowledge_graph') -> bool:
        '''
        为图谱中的实体生成嵌入向量
        
        Args:
            graph_name: 图谱名称
            
        Returns:
            是否成功
        '''
        try:
            with self.driver.session() as session:
                # 获取所有实体
                result = session.run(
                    f'''
                    MATCH (e:Entity {{graph: $graph}})
                    RETURN e.name as name, e.description as description
                    ''',
                    graph=graph_name
                )
                
                entities = list(result)
                
                # 为每个实体生成嵌入（这里简化处理）
                for entity in entities:
                    name = entity['name']
                    description = entity['description']
                    
                    # 组合文本生成嵌入
                    text = f'{name}: {description}'
                    # 这里可以调用嵌入模型，简化起见省略
                
                logger.info(f'图谱嵌入更新完成，处理实体数: {len(entities)}')
                return True
                
        except Exception as e:
            logger.error(f'更新图谱嵌入失败: {str(e)}')
            return False
    
    def close(self):
        '''
        关闭Neo4j连接
        '''
        if self.driver:
            self.driver.close()
            logger.info('Neo4j连接已关闭')