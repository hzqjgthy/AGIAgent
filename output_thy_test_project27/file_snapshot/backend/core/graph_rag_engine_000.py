"""
GraphRAG（图增强的检索增强生成）引擎模块
结合知识图谱和向量检索的混合检索系统
"""

from typing import List, Dict, Any, Optional, Tuple
import networkx as nx
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.docstore.document import Document
import json
import logging
import numpy as np
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GraphRAGEngine:
    """GraphRAG图增强检索引擎"""
    
    def __init__(self, persist_directory: str = "./data/graph"):
        """
        初始化GraphRAG引擎
        
        Args:
            persist_directory: 图数据持久化目录
        """
        self.persist_directory = persist_directory
        
        # 初始化知识图谱
        self.knowledge_graph = nx.DiGraph()
        
        # 初始化嵌入模型
        self.embeddings = HuggingFaceEmbeddings(
            model_name="shibing624/text2vec-base-chinese",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # 节点向量存储
        self.node_embeddings: Dict[str, np.ndarray] = {}
        
        # 实体关系存储
        self.entity_relations: Dict[str, List[Dict]] = defaultdict(list)
        
        logger.info("GraphRAG引擎初始化成功")
    
    def add_knowledge(self, text: str, entities: List[Dict[str, Any]], metadata: Dict = None):
        """
        添加知识到图谱
        
        Args:
            text: 知识文本
            entities: 实体列表 [{"name": "实体名", "type": "实体类型", "description": "描述"}]
            metadata: 元数据
        """
        try:
            # 为文本生成嵌入
            text_embedding = self.embeddings.embed_query(text)
            
            # 添加主节点
            node_id = f"doc_{len(self.knowledge_graph.nodes)}"
            self.knowledge_graph.add_node(
                node_id,
                content=text,
                embedding=text_embedding,
                node_type="document",
                metadata=metadata or {}
            )
            self.node_embeddings[node_id] = np.array(text_embedding)
            
            # 添加实体节点和关系
            for entity in entities:
                entity_id = f"entity_{entity['name']}"
                
                # 如果实体不存在，创建实体节点
                if not self.knowledge_graph.has_node(entity_id):
                    entity_desc = entity.get('description', entity['name'])
                    entity_embedding = self.embeddings.embed_query(entity_desc)
                    
                    self.knowledge_graph.add_node(
                        entity_id,
                        name=entity['name'],
                        entity_type=entity.get('type', 'unknown'),
                        description=entity_desc,
                        embedding=entity_embedding,
                        node_type="entity"
                    )
                    self.node_embeddings[entity_id] = np.array(entity_embedding)
                
                # 添加文档到实体的关系
                self.knowledge_graph.add_edge(node_id, entity_id, relation_type="mentions")
                
                # 记录实体关系
                self.entity_relations[entity['name']].append({
                    'document_id': node_id,
                    'relation': 'mentioned_in',
                    'context': text[:100]  # 保存上下文片段
                })
            
            logger.info(f"成功添加知识，节点数: {len(self.knowledge_graph.nodes)}")
            
        except Exception as e:
            logger.error(f"添加知识失败: {str(e)}")
    
    def build_entity_relations(self, text: str, relation_triples: List[Tuple[str, str, str]]):
        """
        构建实体间的关系
        
        Args:
            text: 上下文文本
            relation_triples: 关系三元组列表 (头实体, 关系, 尾实体)
        """
        try:
            for head, relation, tail in relation_triples:
                head_id = f"entity_{head}"
                tail_id = f"entity_{tail}"
                
                # 确保实体节点存在
                if not self.knowledge_graph.has_node(head_id):
                    self.knowledge_graph.add_node(
                        head_id,
                        name=head,
                        node_type="entity",
                        entity_type="unknown"
                    )
                
                if not self.knowledge_graph.has_node(tail_id):
                    self.knowledge_graph.add_node(
                        tail_id,
                        name=tail,
                        node_type="entity",
                        entity_type="unknown"
                    )
                
                # 添加关系边
                self.knowledge_graph.add_edge(
                    head_id, tail_id,
                    relation_type=relation,
                    context=text[:100]
                )
            
            logger.info(f"成功构建 {len(relation_triples)} 个实体关系")
            
        except Exception as e:
            logger.error(f"构建实体关系失败: {str(e)}")
    
    def graph_traversal_search(self, query: str, max_depth: int = 2, top_k: int = 5) -> List[Dict]:
        """
        基于图遍历的检索
        
        Args:
            query: 查询文本
            max_depth: 最大遍历深度
            top_k: 返回结果数量
            
        Returns:
            检索结果列表
        """
        try:
            # 生成查询嵌入
            query_embedding = np.array(self.embeddings.embed_query(query))
            
            # 计算所有节点与查询的相似度
            similarities = []
            for node_id, node_data in self.knowledge_graph.nodes(data=True):
                if 'embedding' in node_data:
                    node_emb = np.array(node_data['embedding'])
                    # 余弦相似度
                    similarity = np.dot(query_embedding, node_emb) / (
                        np.linalg.norm(query_embedding) * np.linalg.norm(node_emb)
                    )
                    similarities.append((node_id, similarity))
            
            # 按相似度排序
            similarities.sort(key=lambda x: x[1], reverse=True)
            
            # 获取top-k起始节点
            top_nodes = [node_id for node_id, _ in similarities[:top_k]]
            
            # 从这些节点开始遍历图
            results = []
            visited = set()
            
            for start_node in top_nodes:
                # BFS遍历
                queue = [(start_node, 0)]
                
                while queue:
                    current_node, depth = queue.pop(0)
                    
                    if current_node in visited or depth > max_depth:
                        continue
                    
                    visited.add(current_node)
                    node_data = self.knowledge_graph.nodes[current_node]
                    
                    # 收集结果
                    if 'content' in node_data:
                        results.append({
                            'content': node_data['content'],
                            'node_type': node_data.get('node_type', 'unknown'),
                            'metadata': node_data.get('metadata', {}),
                            'similarity': similarities[similarities.index((current_node, 0))][1] if (current_node, 0) in similarities else 0.0
                        })
                    
                    # 添加邻居节点到队列
                    for neighbor in self.knowledge_graph.neighbors(current_node):
                        if neighbor not in visited:
                            queue.append((neighbor, depth + 1))
            
            logger.info(f"图遍历检索完成，找到 {len(results)} 个结果")
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"图遍历检索失败: {str(e)}")
            return []
    
    def entity_aware_search(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        实体感知的检索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            检索结果列表
        """
        try:
            # 提取查询中的实体（简单实现，实际应该用NER）
            query_embedding = self.embeddings.embed_query(query)
            
            # 找到最相关的实体节点
            entity_similarities = []
            for node_id, node_data in self.knowledge_graph.nodes(data=True):
                if node_data.get('node_type') == 'entity' and 'embedding' in node_data:
                    node_emb = np.array(node_data['embedding'])
                    similarity = np.dot(query_embedding, node_emb) / (
                        np.linalg.norm(query_embedding) * np.linalg.norm(node_emb)
                    )
                    entity_similarities.append((node_id, similarity, node_data))
            
            # 按相似度排序
            entity_similarities.sort(key=lambda x: x[1], reverse=True)
            
            # 获取相关实体
            top_entities = entity_similarities[:3]
            
            # 收集这些实体关联的文档
            results = []
            for entity_id, similarity, entity_data in top_entities:
                # 获取提到该实体的所有文档
                for doc_id in self.knowledge_graph.predecessors(entity_id):
                    doc_data = self.knowledge_graph.nodes[doc_id]
                    if doc_data.get('node_type') == 'document':
                        results.append({
                            'content': doc_data.get('content', ''),
                            'entity': entity_data.get('name', ''),
                            'entity_similarity': similarity,
                            'metadata': doc_data.get('metadata', {})
                        })
            
            logger.info(f"实体感知检索完成，找到 {len(results)} 个结果")
            return results[:top_k]
            
        except Exception as e:
            logger.error(f"实体感知检索失败: {str(e)}")
            return []
    
    def hybrid_search(self, query: str, top_k: int = 5) -> List[Dict]:
        """
        混合检索：结合图遍历和实体感知
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            检索结果列表
        """
        try:
            # 执行两种检索
            graph_results = self.graph_traversal_search(query, top_k=top_k)
            entity_results = self.entity_aware_search(query, top_k=top_k)
            
            # 合并和去重结果
            all_results = []
            seen_contents = set()
            
            for result in graph_results + entity_results:
                content = result.get('content', '')
                if content and content not in seen_contents:
                    all_results.append(result)
                    seen_contents.add(content)
            
            logger.info(f"混合检索完成，找到 {len(all_results)} 个结果")
            return all_results[:top_k]
            
        except Exception as e:
            logger.error(f"混合检索失败: {str(e)}")
            return []
    
    def get_graph_statistics(self) -> Dict[str, Any]:
        """获取图谱统计信息"""
        return {
            'total_nodes': self.knowledge_graph.number_of_nodes(),
            'total_edges': self.knowledge_graph.number_of_edges(),
            'entity_nodes': sum(1 for _, data in self.knowledge_graph.nodes(data=True) 
                               if data.get('node_type') == 'entity'),
            'document_nodes': sum(1 for _, data in self.knowledge_graph.nodes(data=True) 
                                 if data.get('node_type') == 'document'),
        }
    
    def save_graph(self, filepath: str = None):
        """保存图谱到文件"""
        if filepath is None:
            filepath = f"{self.persist_directory}/knowledge_graph.gml"
        
        try:
            # 移除嵌入向量（不能序列化numpy数组）
            graph_copy = self.knowledge_graph.copy()
            for node_id in graph_copy.nodes():
                if 'embedding' in graph_copy.nodes[node_id]:
                    del graph_copy.nodes[node_id]['embedding']
            
            nx.write_gml(graph_copy, filepath)
            logger.info(f"图谱已保存到 {filepath}")
        except Exception as e:
            logger.error(f"保存图谱失败: {str(e)}")