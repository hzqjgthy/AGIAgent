from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings
from app.core.config import settings
import numpy as np
from loguru import logger

class VectorRetriever:
    """向量检索器 - 使用ChromaDB进行语义检索"""
    
    def __init__(self):
        self.collection_name = 'knowledge_base'
        self.client = chromadb.PersistentClient(
            path='./data/chroma',
            settings=Settings(anonymized_telemetry=False)
        )
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={'hnsw:space': 'cosine'}
        )
    
    def add_documents(self, documents: List[str], metadata: List[Dict] = None):
        """添加文档到向量数据库"""
        embeddings = self.embedder.encode(documents).tolist()
        ids = [f'doc_{i}_{hash(doc)}' for i, doc in enumerate(documents)]
        
        self.collection.add(
            embeddings=embeddings,
            documents=documents,
            metadatas=metadata or [{} for _ in documents],
            ids=ids
        )
        logger.info(f'添加了 {len(documents)} 个文档到向量数据库')
        return ids
    
    def search(self, query: str, top_k: int = 5, filter_dict: Dict = None) -> List[Dict]:
        """语义检索"""
        query_embedding = self.embedder.encode([query]).tolist()
        
        results = self.collection.query(
            query_embeddings=query_embedding,
            n_results=top_k,
            where=filter_dict
        )
        
        retrieved_docs = []
        for i in range(len(results['ids'][0])):
            retrieved_docs.append({
                'id': results['ids'][0][i],
                'content': results['documents'][0][i],
                'metadata': results['metadatas'][0][i],
                'score': 1 - results['distances'][0][i] if 'distances' in results else 0.0
            })
        
        logger.info(f'检索到 {len(retrieved_docs)} 个相关文档')
        return retrieved_docs
    
    def delete_documents(self, ids: List[str]):
        """删除文档"""
        self.collection.delete(ids=ids)
        logger.info(f'删除了 {len(ids)} 个文档')

class HybridRetriever:
    """混合检索器 - 结合向量检索和关键词检索"""
    
    def __init__(self):
        self.vector_retriever = VectorRetriever()
    
    def search(self, query: str, top_k: int = 5, alpha: float = 0.7) -> List[Dict]:
        """
        混合检索
        alpha: 向量检索权重 (0-1)
        """
        # 向量检索
        vector_results = self.vector_retriever.search(query, top_k=top_k * 2)
        
        # 关键词检索（简单实现）
        keyword_results = self._keyword_search(query, top_k=top_k * 2)
        
        # 融合排序
        fused_results = self._reciprocal_rank_fusion(
            vector_results,
            keyword_results,
            alpha=alpha
        )
        
        return fused_results[:top_k]
    
    def _keyword_search(self, query: str, top_k: int = 5) -> List[Dict]:
        """关键词检索（基于BM25简化版）"""
        # 这里简化实现，实际应该使用专门的全文搜索引擎
        query_terms = set(query.lower().split())
        
        # 从向量数据库获取所有文档进行关键词匹配
        all_docs = self.vector_retriever.collection.get()
        
        scores = []
        for i, doc in enumerate(all_docs['documents']):
            doc_terms = set(doc.lower().split())
            # 计算Jaccard相似度作为关键词匹配分数
            intersection = len(query_terms & doc_terms)
            union = len(query_terms | doc_terms)
            score = intersection / union if union > 0 else 0
            
            if score > 0:
                scores.append({
                    'id': all_docs['ids'][i],
                    'content': doc,
                    'metadata': all_docs['metadatas'][i],
                    'score': score
                })
        
        scores.sort(key=lambda x: x['score'], reverse=True)
        return scores[:top_k]
    
    def _reciprocal_rank_fusion(self, results1: List[Dict], results2: List[Dict], alpha: float = 0.5) -> List[Dict]:
        """倒数排名融合 (RRF)"""
        scores = {}
        
        # 为每个结果分配RRF分数
        for rank, doc in enumerate(results1):
            doc_id = doc['id']
            rrf_score = 1 / (rank + 1)
            scores[doc_id] = {
                'doc': doc,
                'score': alpha * rrf_score
            }
        
        for rank, doc in enumerate(results2):
            doc_id = doc['id']
            rrf_score = 1 / (rank + 1)
            if doc_id in scores:
                scores[doc_id]['score'] += (1 - alpha) * rrf_score
            else:
                scores[doc_id] = {
                    'doc': doc,
                    'score': (1 - alpha) * rrf_score
                }
        
        # 按融合分数排序
        sorted_results = sorted(scores.values(), key=lambda x: x['score'], reverse=True)
        return [item['doc'] for item in sorted_results]

class RAGEngine:
    """RAG引擎 - 整合检索和生成"""
    
    def __init__(self):
        self.retriever = HybridRetriever()
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
    
    def chunk_document(self, text: str, metadata: Dict = None) -> List[Dict]:
        """文档分块"""
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(text):
            end = start + self.chunk_size
            chunk = text[start:end]
            
            chunks.append({
                'content': chunk,
                'metadata': {
                    **(metadata or {}),
                    'chunk_index': chunk_index,
                    'start_pos': start,
                    'end_pos': end
                }
            })
            
            start = end - self.chunk_overlap
            chunk_index += 1
        
        logger.info(f'文档分块完成，共 {len(chunks)} 块')
        return chunks
    
    def index_document(self, text: str, metadata: Dict = None) -> List[str]:
        """索引文档到向量数据库"""
        chunks = self.chunk_document(text, metadata)
        
        documents = [chunk['content'] for chunk in chunks]
        metadatas = [chunk['metadata'] for chunk in chunks]
        
        ids = self.retriever.add_documents(documents, metadatas)
        return ids
    
    def retrieve_and_rerank(self, query: str, top_k: int = 5) -> List[Dict]:
        """检索并重排序"""
        # 混合检索
        results = self.retriever.search(query, top_k=top_k * 2)
        
        # 重排序（这里简化实现，可以使用更复杂的重排序模型）
        reranked_results = self._rerank(query, results)
        
        return reranked_results[:top_k]
    
    def _rerank(self, query: str, results: List[Dict]) -> List[Dict]:
        """重排序结果"""
        # 简单的重排序：基于关键词匹配和语义相似度的组合
        query_lower = query.lower()
        
        for result in results:
            content_lower = result['content'].lower()
            
            # 计算关键词匹配分数
            keyword_score = sum(1 for word in query_lower.split() if word in content_lower)
            keyword_score = keyword_score / len(query_lower.split()) if query_lower.split() else 0
            
            # 组合原始分数和关键词分数
            result['final_score'] = 0.7 * result['score'] + 0.3 * keyword_score
        
        # 按最终分数排序
        results.sort(key=lambda x: x['final_score'], reverse=True)
        return results
    
    def generate_context(self, query: str, top_k: int = 5) -> str:
        """生成RAG上下文"""
        results = self.retrieve_and_rerank(query, top_k)
        
        context_parts = []
        for i, result in enumerate(results, 1):
            context_parts.append(
                f'[来源 {i}] {result["content"]}\n'
                f'(相关度: {result.get("final_score", result["score"]):.2f})'
            )
        
        return '\n\n'.join(context_parts)