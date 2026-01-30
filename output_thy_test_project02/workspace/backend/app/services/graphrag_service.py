"""
GraphRAG服务
实现基于知识图谱的检索增强生成
"""
from typing import List, Dict, Any, Optional, Set, Tuple
from neo4j import GraphDatabase
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain.prompts import PromptTemplate
import re
from loguru import logger
import json

from app.core.config import settings


class GraphRAGService:
    """GraphRAG服务类"""
    
    def __init__(self):
        """初始化GraphRAG服务"""
        # 初始化Neo4j驱动
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
        )
        
        # 初始化LLM
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_API_BASE,
            model=settings.OPENAI_MODEL,
            temperature=0.7
        )
        
        # 初始化嵌入模型（用于实体识别）
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_API_BASE,
            model=settings.OPENAI_EMBEDDING_MODEL
        )
        
        # 创建提示模板
        self.prompt_template = self._create_prompt_template()
        
        logger.info("GraphRAG服务初始化完成")
    
    def _create_prompt_template(self) -> PromptTemplate:
        """创建GraphRAG提示模板"""
        template = """你是一个专业的智能客服助手，基于知识图谱信息回答用户问题。

知识图谱信息：
{graph_context}

用户问题：{question}

请遵循以下要求：
1. 基于图谱中的实体和关系来回答
2. 如果信息不足，可以推断相关关系
3. 回答要体现实体之间的关联性
4. 保持专业、准确的回答风格

回答："""
        
        return PromptTemplate(
            template=template,
            input_variables=["graph_context", "question"]
        )
    
    def close(self):
        """关闭数据库连接"""
        self.driver.close()
    
    def _extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """
        从文本中提取实体
        使用简单的规则和LLM来提取
        """
        try:
            # 使用LLM提取实体
            prompt = f"""从以下文本中提取重要的实体（如产品名、人名、地点、概念等）。
只返回实体列表，每行一个实体。

文本：{text}

实体列表："""
            
            response = self.llm.predict(prompt)
            
            # 解析响应
            entities = []
            for line in response.strip().split('\n'):
                entity = line.strip()
                if entity and len(entity) > 1:
                    entities.append({
                        'name': entity,
                        'type': self._guess_entity_type(entity)
                    })
            
            return entities[:10]  # 限制实体数量
            
        except Exception as e:
            logger.error(f"提取实体失败: {str(e)}")
            return []
    
    def _guess_entity_type(self, entity_name: str) -> str:
        """根据名称猜测实体类型"""
        # 简单的规则
        if any(kw in entity_name for kw in ['产品', '服务', '套餐']):
            return '产品'
        elif any(kw in entity_name for kw in ['问题', '故障', '错误']):
            return '问题'
        elif any(kw in entity_name for kw in ['费用', '价格', '金额']):
            return '费用'
        elif re.match(r'\d{11}', entity_name):
            return '电话'
        else:
            return '概念'
    
    async def create_knowledge_graph(
        self,
        doc_id: int,
        title: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, int]:
        """
        为文档创建知识图谱
        
        Args:
            doc_id: 文档ID
            title: 文档标题
            content: 文档内容
            metadata: 额外元数据
            
        Returns:
            创建的节点和边数量
        """
        try:
            with self.driver.session() as session:
                # 1. 创建文档节点
                doc_node = session.run(
                    """
                    MERGE (d:Document {doc_id: $doc_id})
                    SET d.title = $title, d.content = $content, d.metadata = $metadata
                    RETURN d
                    """,
                    doc_id=doc_id,
                    title=title,
                    content=content[:1000],  # 限制内容长度
                    metadata=json.dumps(metadata or {})
                )
                
                # 2. 提取实体并创建节点
                entities = self._extract_entities(content)
                entity_count = 0
                
                for entity in entities:
                    result = session.run(
                        """
                        MERGE (e:Entity {name: $name, doc_id: $doc_id})
                        SET e.type = $type, e.count = COALESCE(e.count, 0) + 1
                        RETURN e
                        """,
                        name=entity['name'],
                        doc_id=doc_id,
                        type=entity['type']
                    )
                    entity_count += 1
                
                # 3. 创建实体之间的关系
                relation_count = 0
                entity_names = [e['name'] for e in entities]
                
                for i, entity1 in enumerate(entity_names):
                    for entity2 in entity_names[i+1:]:
                        # 为同一文档中的实体创建关联
                        result = session.run(
                            """
                            MATCH (e1:Entity {name: $name1, doc_id: $doc_id})
                            MATCH (e2:Entity {name: $name2, doc_id: $doc_id})
                            MERGE (e1)-[r:RELATED_TO]->(e2)
                            SET r.weight = COALESCE(r.weight, 0) + 1
                            """,
                            name1=entity1,
                            name2=entity2,
                            doc_id=doc_id
                        )
                        relation_count += 1
                
                # 4. 创建文档与实体的关系
                for entity_name in entity_names:
                    session.run(
                        """
                        MATCH (d:Document {doc_id: $doc_id})
                        MATCH (e:Entity {name: $entity_name, doc_id: $doc_id})
                        MERGE (d)-[r:CONTAINS]->(e)
                        """,
                        doc_id=doc_id,
                        entity_name=entity_name
                    )
                
                logger.info(f"知识图谱创建完成 - 节点: {entity_count}, 关系: {relation_count}")
                return {
                    "nodes": entity_count,
                    "edges": relation_count
                }
                
        except Exception as e:
            logger.error(f"创建知识图谱失败: {str(e)}")
            raise
    
    async def search_graph(
        self,
        query: str,
        max_depth: int = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        在知识图谱中搜索相关实体
        
        Args:
            query: 查询文本
            max_depth: 最大遍历深度
            limit: 返回结果数量限制
            
        Returns:
            相关实体和路径信息
        """
        try:
            max_depth = max_depth or settings.GRAPH_RAG_MAX_DEPTH
            
            with self.driver.session() as session:
                # 提取查询中的关键词
                query_entities = self._extract_entities(query)
                entity_names = [e['name'] for e in query_entities]
                
                if not entity_names:
                    # 如果没有提取到实体，尝试全文搜索
                    results = session.run(
                        """
                        MATCH (e:Entity)
                        WHERE e.name CONTAINS $query
                        RETURN e
                        LIMIT $limit
                        """,
                        query=query,
                        limit=limit
                    )
                    entities = [record['e'] for record in results]
                else:
                    # 使用提取的实体进行搜索
                    entities = []
                    for entity_name in entity_names[:5]:  # 限制搜索的实体数
                        results = session.run(
                            """
                            MATCH (e:Entity {name: $entity_name})
                            OPTIONAL MATCH path = (e)-[r:RELATED_TO*1..{max_depth}]-(related)
                            RETURN e, path, related
                            LIMIT $limit
                            """,
                            entity_name=entity_name,
                            max_depth=max_depth,
                            limit=limit
                        )
                        
                        for record in results:
                            if record['e']:
                                entities.append(record['e'])
                            if record['related']:
                                entities.append(record['related'])
                
                # 去重并格式化结果
                seen = set()
                formatted_results = []
                
                for entity in entities:
                    if entity and entity.get('name') and entity['name'] not in seen:
                        seen.add(entity['name'])
                        formatted_results.append({
                            'name': entity['name'],
                            'type': entity.get('type', 'Unknown'),
                            'doc_id': entity.get('doc_id'),
                            'count': entity.get('count', 0)
                        })
                
                logger.info(f"图谱搜索完成，查询: {query}, 结果数: {len(formatted_results)}")
                return formatted_results[:limit]
                
        except Exception as e:
            logger.error(f"图谱搜索失败: {str(e)}")
            return []
    
    async def get_entity_relationships(
        self,
        entity_name: str,
        max_depth: int = 2
    ) -> Dict[str, Any]:
        """
        获取实体的关系网络
        
        Args:
            entity_name: 实体名称
            max_depth: 遍历深度
            
        Returns:
            实体的关系网络数据
        """
        try:
            with self.driver.session() as session:
                # 获取实体及其关系
                result = session.run(
                    """
                    MATCH (e:Entity {name: $entity_name})
                    OPTIONAL MATCH path = (e)-[r*1..{max_depth}]-(related)
                    RETURN e, collect(DISTINCT related) as related_entities
                    """,
                    entity_name=entity_name,
                    max_depth=max_depth
                )
                
                record = result.single()
                
                if not record:
                    return {
                        "entity": entity_name,
                        "relationships": [],
                        "nodes": [],
                        "edges": []
                    }
                
                # 构建节点和边列表
                nodes = []
                edges = []
                seen = set()
                
                # 添加中心节点
                center_entity = record['e']
                nodes.append({
                    'id': center_entity['name'],
                    'label': center_entity.get('type', 'Entity'),
                    'properties': dict(center_entity)
                })
                seen.add(center_entity['name'])
                
                # 添加相关节点和边
                for related in record['related_entities']:
                    if related and related.get('name') not in seen:
                        seen.add(related['name'])
                        nodes.append({
                            'id': related['name'],
                            'label': related.get('type', 'Entity'),
                            'properties': dict(related)
                        })
                        
                        # 添加边
                        edges.append({
                            'from': center_entity['name'],
                            'to': related['name'],
                            'label': 'RELATED_TO'
                        })
                
                return {
                    "entity": entity_name,
                    "nodes": nodes,
                    "edges": edges,
                    "stats": {
                        "total_nodes": len(nodes),
                        "total_edges": len(edges)
                    }
                }
                
        except Exception as e:
            logger.error(f"获取实体关系失败: {str(e)}")
            return {
                "entity": entity_name,
                "relationships": [],
                "nodes": [],
                "edges": []
            }
    
    async def generate_answer_with_graph(
        self,
        question: str,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        使用知识图谱生成答案
        
        Args:
            question: 用户问题
            conversation_history: 对话历史
            
        Returns:
            生成的答案和相关图谱信息
        """
        try:
            # 1. 在图谱中搜索相关实体
            graph_results = await self.search_graph(question)
            
            if not graph_results:
                return {
                    "answer": "抱歉，我在知识图谱中没有找到相关信息。",
                    "sources": [],
                    "graph_context": None,
                    "confidence": 0.0
                }
            
            # 2. 构建图谱上下文
            graph_context = self._format_graph_context(graph_results)
            
            # 3. 获取主要实体的关系网络
            main_entity = graph_results[0]['name'] if graph_results else None
            entity_relations = None
            
            if main_entity:
                entity_relations = await self.get_entity_relationships(main_entity)
            
            # 4. 使用LLM生成答案
            prompt = self.prompt_template.format(
                graph_context=graph_context,
                question=question
            )
            
            # 添加对话历史
            if conversation_history:
                history_text = "\n".join([
                    f"{msg['role']}: {msg['content']}"
                    for msg in conversation_history[-3:]
                ])
                prompt = f"之前的对话历史：\n{history_text}\n\n{prompt}"
            
            response = self.llm.predict(prompt)
            
            # 5. 计算置信度
            confidence = min(len(graph_results) * 0.2, 1.0)
            
            # 6. 格式化来源
            sources = [
                {
                    "type": "graph_entity",
                    "name": result['name'],
                    "entity_type": result['type'],
                    "doc_id": result.get('doc_id')
                }
                for result in graph_results[:5]
            ]
            
            logger.info(f"GraphRAG生成答案完成，置信度: {confidence:.2f}")
            
            return {
                "answer": response.strip(),
                "sources": sources,
                "graph_context": entity_relations,
                "confidence": confidence
            }
            
        except Exception as e:
            logger.error(f"GraphRAG生成答案失败: {str(e)}")
            return {
                "answer": "抱歉，生成答案时出现错误，请稍后重试。",
                "sources": [],
                "graph_context": None,
                "confidence": 0.0
            }
    
    def _format_graph_context(self, graph_results: List[Dict[str, Any]]) -> str:
        """格式化图谱上下文"""
        context_parts = []
        
        for result in graph_results[:10]:
            part = f"- {result['name']} (类型: {result['type']}"
            if result.get('count'):
                part += f", 出现次数: {result['count']}"
            part += ")"
            context_parts.append(part)
        
        return "\n".join(context_parts)
    
    async def get_graph_statistics(self) -> Dict[str, Any]:
        """获取知识图谱统计信息"""
        try:
            with self.driver.session() as session:
                # 获取节点和边数量
                node_result = session.run("MATCH (n) RETURN count(n) as count")
                edge_result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
                
                node_count = node_result.single()['count']
                edge_count = edge_result.single()['count']
                
                # 获取实体类型分布
                type_result = session.run(
                    """
                    MATCH (e:Entity)
                    RETURN e.type as type, count(e) as count
                    ORDER BY count DESC
                    LIMIT 10
                    """
                )
                
                type_distribution = [
                    {"type": record['type'], "count": record['count']}
                    for record in type_result
                ]
                
                return {
                    "total_nodes": node_count,
                    "total_edges": edge_count,
                    "entity_types": type_distribution
                }
                
        except Exception as e:
            logger.error(f"获取图谱统计失败: {str(e)}")
            return {
                "total_nodes": 0,
                "total_edges": 0,
                "entity_types": []
            }
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            stats = await self.get_graph_statistics()
            return {
                "status": "healthy",
                "statistics": stats
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }


# 创建全局GraphRAG服务实例
graphrag_service = GraphRAGService()