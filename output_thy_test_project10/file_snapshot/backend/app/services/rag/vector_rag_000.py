from typing import List, Dict, Optional
from loguru import logger
import os
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from app.core.config import settings

class VectorRAGService:
    """向量RAG服务"""
    
    def __init__(self):
        self.client = None
        self.encoder = None
        self.collection_name = settings.QDRANT_COLLECTION
        self._initialize()
    
    def _initialize(self):
        """初始化Qdrant客户端和编码器"""
        try:
            # 初始化Qdrant客户端
            self.client = QdrantClient(
                host=settings.QDRANT_HOST,
                port=settings.QDRANT_PORT
            )
            
            # 初始化文本编码器
            self.encoder = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            
            # 创建collection（如果不存在）
            self._create_collection()
            
            logger.info('Vector RAG服务初始化成功')
        except Exception as e:
            logger.error(f'Vector RAG服务初始化失败: {str(e)}')
            raise
    
    def _create_collection(self):
        """创建向量集合"""
        try:
            collections = self.client.get_collections().collections
            collection_names = [col.name for col in collections]
            
            if self.collection_name not in collection_names:
                self.client.create_collection(
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=384,  # MiniLM-L12-v2的向量维度
                        distance=Distance.COSINE
                    )
                )
                logger.info(f'创建向量集合: {self.collection_name}')
        except Exception as e:
            logger.error(f'创建集合失败: {str(e)}')
    
    def add_documents(self, documents: List[Dict[str, any]]) -> List[str]:
        """
        添加文档到向量数据库
        
        Args:
            documents: 文档列表，每个文档包含content, metadata等
            
        Returns:
            插入的文档ID列表
        """
        try:
            points = []
            doc_ids = []
            
            for idx, doc in enumerate(documents):
                # 生成向量
                text = doc.get('content', '')
                vector = self.encoder.encode(text).tolist()
                
                # 创建点
                point_id = f'{doc.get("doc_id", "doc")}_{idx}'
                point = PointStruct(
                    id=point_id,
                    vector=vector,
                    payload={
                        'content': text,
                        'metadata': doc.get('metadata', {}),
                        'doc_id': doc.get('doc_id', ''),
                        'chunk_index': idx
                    }
                )
                points.append(point)
                doc_ids.append(point_id)
            
            # 批量插入
            self.client.upsert(
                collection_name=self.collection_name,
                points=points
            )
            
            logger.info(f'成功添加 {len(doc_ids)} 个文档到向量数据库')
            return doc_ids
            
        except Exception as e:
            logger.error(f'添加文档失败: {str(e)}')
            return []
    
    def search(self, query: str, top_k: int = 5, filter_dict: Optional[Dict] = None) -> List[Dict]:
        """
        向量搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            filter_dict: 过滤条件
            
        Returns:
            搜索结果列表
        """
        try:
            # 生成查询向量
            query_vector = self.encoder.encode(query).tolist()
            
            # 构建过滤条件
            query_filter = None
            if filter_dict:
                conditions = []
                for key, value in filter_dict.items():
                    conditions.append(
                        FieldCondition(
                            key=key,
                            match=MatchValue(value=value)
                        )
                    )
                if conditions:
                    query_filter = Filter(must=conditions)
            
            # 搜索
            search_results = self.client.search(
                collection_name=self.collection_name,
                query_vector=query_vector,
                limit=top_k,
                query_filter=query_filter,
                score_threshold=0.5
            )
            
            # 格式化结果
            results = []
            for result in search_results:
                results.append({
                    'content': result.payload.get('content', ''),
                    'score': result.score,
                    'metadata': result.payload.get('metadata', {}),
                    'doc_id': result.payload.get('doc_id', ''),
                    'chunk_index': result.payload.get('chunk_index', 0)
                })
            
            logger.info(f'向量搜索完成，返回 {len(results)} 个结果')
            return results
            
        except Exception as e:
            logger.error(f'向量搜索失败: {str(e)}')
            return []
    
    def delete_document(self, doc_id: str) -> bool:
        """
        删除文档
        
        Args:
            doc_id: 文档ID
            
        Returns:
            是否删除成功
        """
        try:
            # 构建过滤条件
            query_filter = Filter(
                must=[
                    FieldCondition(
                        key='doc_id',
                        match=MatchValue(value=doc_id)
                    )
                ]
            )
            
            # 删除
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=query_filter
            )
            
            logger.info(f'成功删除文档: {doc_id}')
            return True
            
        except Exception as e:
            logger.error(f'删除文档失败: {str(e)}')
            return False
    
    def get_collection_info(self) -> Dict:
        """获取集合信息"""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                'name': info.config.params.vectors.size,
                'points_count': info.points_count,
                'status': info.status
            }
        except Exception as e:
            logger.error(f'获取集合信息失败: {str(e)}')
            return {}

# 创建全局实例
vector_rag_service = VectorRAGService()