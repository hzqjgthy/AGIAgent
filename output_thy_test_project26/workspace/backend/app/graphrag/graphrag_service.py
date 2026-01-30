from typing import List, Dict, Any, Optional, Tuple
from neo4j import GraphDatabase
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from ..core.config import settings
from loguru import logger
import json
import re

# 定义实体模型
class Entity(BaseModel):
    name: str = Field(description='实体名称')
    type: str = Field(description='实体类型')
    description: str = Field(description='实体描述')

# 定义关系模型
class Relation(BaseModel):
    source: str = Field(description='源实体名称')
    target: str = Field(description='目标实体名称')
    relation_type: str = Field(description='关系类型')
    description: str = Field(description='关系描述')

# 定义知识图谱模型
class KnowledgeGraph(BaseModel):
    entities: List[Entity] = Field(description='实体列表')
    relations: List[Relation] = Field(description='关系列表')

class GraphRAGService:
    """GraphRAG知识图谱服务"""
    
    def __init__(self):
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            model=settings.OPENAI_MODEL,
            temperature=0
        )
        self._init_database()
        logger.info('GraphRAG服务初始化成功')
    
    def _init_database(self):
        """初始化数据库"""
        try:
            with self.driver.session() as session:
                # 创建约束
                session.run('CREATE CONSTRAINT entity_name IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE')
                logger.info('Neo4j数据库约束创建成功')
        except Exception as e:
            logger.warning(f'创建约束失败（可能已存在）: {str(e)}')
    
    def close(self):
        """关闭数据库连接"""
        self.driver.close()
    
    def extract_knowledge_graph(self, text: str) -> KnowledgeGraph:
        """从文本中提取知识图谱"""
        try:
            # 创建提示模板
            template = '''你是一个专业的知识图谱提取专家。请从以下文本中提取实体和关系。

文本内容:
{text}

请提取:
1. 实体（Entity）：文本中的重要概念、人物、组织、产品等
2. 关系（Relation）：实体之间的关系

要求:
- 实体类型包括：概念、人物、组织、产品、事件、地点等
- 关系类型包括：属于、包含、相关、依赖、影响等
- 只提取明确提到的实体和关系，不要编造
- 每个实体和关系都要有清晰的描述

请以JSON格式返回，格式如下:
{{
  "entities": [
    {{"name": "实体名称", "type": "实体类型", "description": "实体描述"}}
  ],
  "relations": [
    {{"source": "源实体", "target": "目标实体", "relation_type": "关系类型", "description": "关系描述"}}
  ]
}}'''
            
            prompt = PromptTemplate(template=template, input_variables=['text'])
            
            # 使用LLM提取
            from langchain.chains import LLMChain
            chain = LLMChain(llm=self.llm, prompt=prompt)
            
            result = chain.run(text=text)
            
            # 解析JSON结果
            try:
                # 清理可能的markdown代码块标记
                cleaned_result = result.strip()
                if cleaned_result.startswith('```'):
                    cleaned_result = '\n'.join(cleaned_result.split('\n')[1:-1])
                
                kg_data = json.loads(cleaned_result)
                return KnowledgeGraph(**kg_data)
            except json.JSONDecodeError:
                # 如果JSON解析失败，手动解析
                entities = self._extract_entities(text)
                relations = self._extract_relations(text, entities)
                return KnowledgeGraph(entities=entities, relations=relations)
                
        except Exception as e:
            logger.error(f'提取知识图谱失败: {str(e)}')
            # 返回空的知识图谱
            return KnowledgeGraph(entities=[], relations=[])
    
    def _extract_entities(self, text: str) -> List[Entity]:
        """简单的实体提取（备用方案）"""
        entities = []
        
        # 简单的关键词提取
        keywords = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
        for keyword in set(keywords[:10]):  # 限制数量
            entities.append(Entity(
                name=keyword,
                type='概念',
                description=f'从文本中提取的实体: {keyword}'
            ))
        
        return entities
    
    def _extract_relations(self, text: str, entities: List[Entity]) -> List[Relation]:
        """简单的关系提取（备用方案）"""
        relations = []
        
        # 创建简单的关系
        for i in range(len(entities) - 1):
            relations.append(Relation(
                source=entities[i].name,
                target=entities[i + 1].name,
                relation_type='相关',
                description='从文本中提取的关系'
            ))
        
        return relations
    
    def add_knowledge_graph(self, kg: KnowledgeGraph, document_id: Optional[int] = None) -> bool:
        """将知识图谱添加到Neo4j"""
        try:
            with self.driver.session() as session:
                # 添加实体
                for entity in kg.entities:
                    session.run(
                        '''
                        MERGE (e:Entity {name: $name})
                        SET e.type = $type, 
                            e.description = $description,
                            e.document_id = $document_id
                        ''',
                        name=entity.name,
                        type=entity.type,
                        description=entity.description,
                        document_id=document_id
                    )
                
                # 添加关系
                for relation in kg.relations:
                    session.run(
                        '''
                        MATCH (source:Entity {name: $source})
                        MATCH (target:Entity {name: $target})
                        MERGE (source)-[r:RELATES_TO]->(target)
                        SET r.relation_type = $relation_type,
                            r.description = $description,
                            r.document_id = $document_id
                        ''',
                        source=relation.source,
                        target=relation.target,
                        relation_type=relation.relation_type,
                        description=relation.description,
                        document_id=document_id
                    )
                
                logger.info(f'成功添加知识图谱: {len(kg.entities)} 个实体, {len(kg.relations)} 个关系')
                return True
                
        except Exception as e:
            logger.error(f'添加知识图谱到Neo4j失败: {str(e)}')
            return False
    
    def graph_search(self, query: str, depth: int = 2) -> List[Dict[str, Any]]:
        """在知识图谱中搜索"""
        try:
            with self.driver.session() as session:
                # 搜索相关实体
                result = session.run(
                    '''
                    MATCH (e:Entity)
                    WHERE e.name CONTAINS $query OR e.description CONTAINS $query
                    OPTIONAL MATCH path = (e)-[r*1..{depth}]-(related)
                    RETURN e, path, related
                    LIMIT 20
                    ''',
                    query=query,
                    depth=depth
                )
                
                nodes = []
                for record in result:
                    entity = record['e']
                    nodes.append({
                        'name': entity['name'],
                        'type': entity.get('type', 'Unknown'),
                        'description': entity.get('description', ''),
                        'properties': dict(entity)
                    })
                
                logger.info(f'从知识图谱中检索到 {len(nodes)} 个相关实体')
                return nodes
                
        except Exception as e:
            logger.error(f'知识图谱搜索失败: {str(e)}')
            return []
    
    def get_entity_relations(self, entity_name: str, depth: int = 2) -> Dict[str, Any]:
        """获取实体的关系网络"""
        try:
            with self.driver.session() as session:
                result = session.run(
                    '''
                    MATCH (e:Entity {name: $entity_name})
                    OPTIONAL MATCH (e)-[r*1..{depth}]-(related)
                    RETURN e, collect(DISTINCT related) as related_entities
                    ''',
                    entity_name=entity_name,
                    depth=depth
                )
                
                record = result.single()
                if not record:
                    return None
                
                entity = record['e']
                related = record['related_entities']
                
                return {
                    'entity': {
                        'name': entity['name'],
                        'type': entity.get('type', 'Unknown'),
                        'description': entity.get('description', '')
                    },
                    'related_entities': [
                        {
                            'name': r['name'],
                            'type': r.get('type', 'Unknown'),
                            'description': r.get('description', '')
                        }
                        for r in related
                        if r is not None
                    ]
                }
                
        except Exception as e:
            logger.error(f'获取实体关系失败: {str(e)}')
            return None
    
    def graph_rag_search(self, query: str) -> List[str]:
        """GraphRAG增强搜索：返回相关实体的描述"""
        try:
            # 搜索相关实体
            entities = self.graph_search(query, depth=2)
            
            # 提取实体描述作为上下文
            contexts = []
            for entity in entities[:5]:  # 限制返回数量
                context = f"实体: {entity['name']}\n类型: {entity['type']}\n描述: {entity['description']}"
                contexts.append(context)
            
            return contexts
            
        except Exception as e:
            logger.error(f'GraphRAG搜索失败: {str(e)}')
            return []
    
    def get_statistics(self) -> Dict[str, int]:
        """获取知识图谱统计信息"""
        try:
            with self.driver.session() as session:
                entity_count = session.run('MATCH (e:Entity) RETURN count(e) as count').single()['count']
                relation_count = session.run('MATCH ()-[r]->() RETURN count(r) as count').single()['count']
                
                return {
                    'entity_count': entity_count,
                    'relation_count': relation_count
                }
        except Exception as e:
            logger.error(f'获取统计信息失败: {str(e)}')
            return {'entity_count': 0, 'relation_count': 0}
    
    def clear_database(self) -> bool:
        """清空知识图谱"""
        try:
            with self.driver.session() as session:
                session.run('MATCH (n) DETACH DELETE n')
                logger.info('成功清空知识图谱')
                return True
        except Exception as e:
            logger.error(f'清空知识图谱失败: {str(e)}')
            return False

# 全局GraphRAG服务实例
graphrag_service = GraphRAGService()