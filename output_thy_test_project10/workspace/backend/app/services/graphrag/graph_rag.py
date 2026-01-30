"""
图检索服务
使用Neo4j图数据库进行知识图谱检索
"""
from typing import List, Dict, Any, Optional
from loguru import logger
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable

from app.core.config import settings


class GraphRAGService:
    """图检索服务"""
    
    def __init__(self):
        """初始化Neo4j驱动"""
        self.driver = None
        self._initialize_driver()
    
    def _initialize_driver(self):
        """初始化Neo4j驱动"""
        try:
            uri = f"bolt://{settings.NEO4J_HOST}:{settings.NEO4J_BOLT_PORT}"
            self.driver = GraphDatabase.driver(
                uri,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            # 测试连接
            self.driver.verify_connectivity()
            logger.success("图数据库连接成功")
        except Exception as e:
            logger.warning(f"图数据库连接失败: {e}")
            self.driver = None
    
    def close(self):
        """关闭驱动连接"""
        if self.driver:
            self.driver.close()
    
    async def search(
        self,
        query: str,
        top_k: int = 5,
        entity_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        图检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            entity_type: 实体类型过滤
        
        Returns:
            检索结果列表
        """
        try:
            if not self.driver:
                logger.warning("图数据库未连接")
                return []
            
            # 提取查询中的关键实体（简化版，实际应使用NER）
            entities = self._extract_entities(query)
            
            if not entities:
                return []
            
            # 构建Cypher查询
            cypher = self._build_search_query(entities, entity_type, top_k)
            
            # 执行查询
            with self.driver.session() as session:
                result = session.run(cypher)
                records = list(result)
            
            # 格式化结果
            formatted_results = []
            for record in records:
                formatted_results.append({
                    "content": record.get("content", ""),
                    "metadata": {
                        "entity_type": record.get("entity_type", ""),
                        "relationships": record.get("relationships", []),
                        "confidence": record.get("confidence", 0.0)
                    },
                    "score": record.get("confidence", 0.0)
                })
            
            return formatted_results
            
        except Exception as e:
            logger.error(f"图检索失败: {e}")
            return []
    
    def _extract_entities(self, text: str) -> List[str]:
        """
        从文本中提取实体
        
        Args:
            text: 输入文本
        
        Returns:
            实体列表
        """
        # 简化版实现：提取关键词
        # 实际应该使用命名实体识别（NER）模型
        import re
        
        # 移除特殊字符，保留中英文和数字
        clean_text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text)
        words = clean_text.split()
        
        # 过滤停用词和短词
        stop_words = {'的', '是', '在', '和', '与', '或', '但', '如果', '那么', 'the', 'a', 'an', 'is', 'are', 'and', 'or', 'but', 'if', 'then'}
        entities = [w for w in words if len(w) > 1 and w not in stop_words]
        
        return entities[:5]  # 返回前5个实体
    
    def _build_search_query(
        self,
        entities: List[str],
        entity_type: Optional[str],
        limit: int
    ) -> str:
        """
        构建Cypher查询语句
        
        Args:
            entities: 实体列表
            entity_type: 实体类型
            limit: 结果数量限制
        
        Returns:
            Cypher查询语句
        """
        # 基础查询：查找包含实体的节点和其关系
        cypher = """
        MATCH (e:Entity)
        WHERE any(entity IN $entities WHERE e.name CONTAINS entity)
        """
        
        if entity_type:
            cypher += f" AND e.type = '{entity_type}'"
        
        cypher += """
        OPTIONAL MATCH (e)-[r]-(related)
        RETURN e.content as content,
               e.type as entity_type,
               collect(DISTINCT type(r) + '->' + coalesce(related.name, 'Unknown')) as relationships,
               size((e)--()) as confidence
        ORDER BY confidence DESC
        LIMIT $limit
        """
        
        return cypher
    
    def index_document(
        self,
        doc_id: int,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        将文档索引到图数据库
        
        Args:
            doc_id: 文档ID
            content: 文档内容
            metadata: 元数据
        
        Returns:
            是否成功
        """
        try:
            if not self.driver:
                logger.warning("图数据库未连接")
                return False
            
            with self.driver.session() as session:
                # 创建文档节点
                session.run(
                    """
                    MERGE (d:Document {id: $doc_id})
                    SET d.content = $content,
                        d.filename = $filename,
                        d.updated_at = datetime()
                    """,
                    doc_id=doc_id,
                    content=content[:1000],  # 保存前1000字符作为摘要
                    filename=metadata.get("filename", "") if metadata else ""
                )
                
                # 提取实体并创建关系
                entities = self._extract_entities(content)
                
                for entity in entities:
                    # 创建实体节点
                    session.run(
                        """
                        MERGE (e:Entity {name: $name})
                        ON CREATE SET e.type = 'Keyword', e.created_at = datetime()
                        """,
                        name=entity
                    )
                    
                    # 创建文档-实体关系
                    session.run(
                        """
                        MATCH (d:Document {id: $doc_id})
                        MATCH (e:Entity {name: $entity})
                        MERGE (d)-[r:CONTAINS]->(e)
                        ON CREATE SET r.created_at = datetime()
                        """,
                        doc_id=doc_id,
                        entity=entity
                    )
                
                # 提取实体间关系（简化版）
                for i, entity1 in enumerate(entities):
                    for entity2 in entities[i+1:]:
                        session.run(
                            """
                            MATCH (e1:Entity {name: $entity1})
                            MATCH (e2:Entity {name: $entity2})
                            MERGE (e1)-[r:RELATED_TO]->(e2)
                            ON CREATE SET r.weight = 1, r.created_at = datetime()
                            ON MATCH SET r.weight = r.weight + 1
                            """,
                            entity1=entity1,
                            entity2=entity2
                        )
            
            logger.success(f"文档 {doc_id} 图谱索引完成，提取 {len(entities)} 个实体")
            return True
            
        except Exception as e:
            logger.error(f"图谱索引失败: {e}")
            return False
    
    def delete_document(self, doc_id: int) -> bool:
        """
        从图数据库删除文档
        
        Args:
            doc_id: 文档ID
        
        Returns:
            是否成功
        """
        try:
            if not self.driver:
                return False
            
            with self.driver.session() as session:
                # 删除文档节点及其关系
                session.run(
                    """
                    MATCH (d:Document {id: $doc_id})
                    DETACH DELETE d
                    """,
                    doc_id=doc_id
                )
            
            logger.success(f"删除文档 {doc_id} 的图谱索引")
            return True
            
        except Exception as e:
            logger.error(f"删除图谱索引失败: {e}")
            return False
    
    def get_knowledge_graph(
        self,
        entity_name: str,
        depth: int = 2
    ) -> Dict[str, Any]:
        """
        获取实体周边的知识图谱子图
        
        Args:
            entity_name: 实体名称
            depth: 探索深度
        
        Returns:
            图谱数据（节点和边）
        """
        try:
            if not self.driver:
                return {"nodes": [], "edges": []}
            
            cypher = f"""
            MATCH (e:Entity {{name: $entity_name}})
            CALL apoc.path.subgraphAll(e, {{
                maxLevel: {depth},
                relationshipFilter: "RELATED_TO|CONTAINS"
            }})
            YIELD nodes, relationships
            RETURN nodes, relationships
            """
            
            with self.driver.session() as session:
                result = session.run(cypher, entity_name=entity_name)
                record = result.single()
                
                if not record:
                    return {"nodes": [], "edges": []}
                
                nodes = []
                edges = []
                
                for node in record["nodes"]:
                    nodes.append({
                        "id": node.element_id,
                        "label": node.get("name", "Unknown"),
                        "type": list(node.labels)[0] if node.labels else "Unknown"
                    })
                
                for rel in record["relationships"]:
                    edges.append({
                        "source": rel.start_node.element_id,
                        "target": rel.end_node.element_id,
                        "label": rel.type
                    })
                
                return {"nodes": nodes, "edges": edges}
                
        except Exception as e:
            logger.error(f"获取知识图谱失败: {e}")
            return {"nodes": [], "edges": []}


# 全局单例
graph_rag_service = GraphRAGService()