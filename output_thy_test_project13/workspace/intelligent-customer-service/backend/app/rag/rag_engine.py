"""
RAG（检索增强生成）引擎实现
提供文档向量化、检索和生成能力
"""

from typing import List, Dict, Any, Optional, Tuple
import logging
from datetime import datetime
import numpy as np
from pathlib import Path

from sqlalchemy.orm import Session
from pymilvus import (
    connections, Collection, FieldSchema, CollectionSchema, 
    DataType, utility, AnnSearchResult
)
from sentence_transformers import SentenceTransformer
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Milvus
from langchain_openai import OpenAIEmbeddings
from langchain.docstore.document import Document

from app.core.config import settings
from app.models.models import Document as DBDocument, DocumentChunk
from app.models.schemas import RAGQueryRequest, RAGQueryResponse

logger = logging.getLogger(__name__)


class RAGEngine:
    """RAG引擎类"""
    
    def __init__(self):
        """初始化RAG引擎"""
        self.embedder = None
        self.milvus_collection = None
        self.text_splitter = None
        self.is_initialized = False
        
    async def initialize(self):
        """初始化RAG引擎"""
        try:
            logger.info("正在初始化RAG引擎...")
            
            # 初始化embedding模型
            if settings.OPENAI_API_KEY:
                logger.info(f"使用OpenAI embedding模型: {settings.OPENAI_EMBEDDING_MODEL}")
                self.embedder = OpenAIEmbeddings(
                    model=settings.OPENAI_EMBEDDING_MODEL,
                    openai_api_key=settings.OPENAI_API_KEY
                )
            else:
                logger.info("使用本地SentenceTransformer模型")
                self.embedder = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
            
            # 初始化Milvus连接
            connections.connect(
                alias="default",
                host=settings.MILVUS_HOST,
                port=settings.MILVUS_PORT
            )
            logger.info(f"已连接到Milvus: {settings.MILVUS_HOST}:{settings.MILVUS_PORT}")
            
            # 创建或获取collection
            self._ensure_collection_exists()
            
            # 初始化文本分割器
            self.text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP,
                length_function=len,
                separators=["\n\n", "\n", "。", ".", " ", ""]
            )
            
            self.is_initialized = True
            logger.info("RAG引擎初始化成功")
            
        except Exception as e:
            logger.error(f"RAG引擎初始化失败: {str(e)}", exc_info=True)
            raise
    
    def _ensure_collection_exists(self):
        """确保Milvus集合存在"""
        collection_name = settings.MILVUS_COLLECTION_NAME
        
        if utility.has_collection(collection_name):
            logger.info(f"Collection '{collection_name}' 已存在")
            self.milvus_collection = Collection(collection_name)
        else:
            logger.info(f"创建新的Collection: {collection_name}")
            
            # 定义schema
            fields = [
                FieldSchema(name="id", dtype=DataType.VARCHAR, is_primary=True, max_length=100),
                FieldSchema(name="doc_id", dtype=DataType.VARCHAR, max_length=100),
                FieldSchema(name="chunk_index", dtype=DataType.INT64),
                FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=65535),
                FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=384),
                FieldSchema(name="kb_id", dtype=DataType.VARCHAR, max_length=100),
                FieldSchema(name="metadata", dtype=DataType.JSON),
            ]
            
            schema = CollectionSchema(
                fields=fields,
                description="智能客服系统文档向量存储",
                enable_dynamic_field=True
            )
            
            self.milvus_collection = Collection(
                name=collection_name,
                schema=schema
            )
            
            # 创建索引
            index_params = {
                "index_type": "IVF_FLAT",
                "metric_type": "COSINE",
                "params": {"nlist": 128}
            }
            self.milvus_collection.create_index(
                field_name="embedding",
                index_params=index_params
            )
            logger.info(f"Collection '{collection_name}' 创建成功")
    
    async def index_document(self, doc: DBDocument, db: Session) -> int:
        """
        将文档索引到向量数据库
        
        Args:
            doc: 文档对象
            db: 数据库会话
            
        Returns:
            创建的分块数量
        """
        try:
            logger.info(f"正在索引文档: {doc.title}")
            
            # 分割文档
            if not doc.content:
                logger.warning(f"文档 {doc.id} 内容为空，跳过索引")
                return 0
            
            chunks = self.text_splitter.split_text(doc.content)
            logger.info(f"文档分割为 {len(chunks)} 个分块")
            
            # 生成embeddings
            if hasattr(self.embedder, 'encode'):
                # SentenceTransformer
                embeddings = self.embedder.encode(chunks, convert_to_numpy=True)
            else:
                # OpenAI embeddings
                embeddings = np.array(self.embedder.embed_documents(chunks))
            
            # 准备数据插入Milvus
            data = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_id = f"{doc.id}_{i}"
                
                # 保存到数据库
                db_chunk = DocumentChunk(
                    doc_id=doc.id,
                    chunk_index=i,
                    content=chunk,
                    embedding=embedding.tolist() if isinstance(embedding, np.ndarray) else embedding,
                    metadata={
                        "doc_title": doc.title,
                        "file_type": doc.file_type
                    }
                )
                db.add(db_chunk)
                
                # 准备Milvus数据
                data.append({
                    "id": chunk_id,
                    "doc_id": str(doc.id),
                    "chunk_index": i,
                    "content": chunk,
                    "embedding": embedding.tolist() if isinstance(embedding, np.ndarray) else embedding,
                    "kb_id": str(doc.kb_id),
                    "metadata": {
                        "doc_title": doc.title,
                        "file_type": doc.file_type,
                        "created_at": datetime.now().isoformat()
                    }
                })
            
            # 插入到Milvus
            if data:
                self.milvus_collection.insert(data)
                self.milvus_collection.flush()
                logger.info(f"成功索引 {len(data)} 个分块到Milvus")
            
            # 更新文档状态
            doc.status = "completed"
            db.commit()
            
            return len(chunks)
            
        except Exception as e:
            logger.error(f"索引文档失败: {str(e)}", exc_info=True)
            db.rollback()
            doc.status = "failed"
            db.commit()
            raise
    
    async def search(
        self, 
        query: str, 
        top_k: int = 5,
        kb_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        搜索相关文档
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            kb_id: 知识库ID过滤
            
        Returns:
            搜索结果列表
        """
        try:
            # 生成查询embedding
            if hasattr(self.embedder, 'encode'):
                query_embedding = self.embedder.encode([query], convert_to_numpy=True)[0]
            else:
                query_embedding = self.embedder.embed_query(query)
            
            # 构建搜索参数
            search_params = {"metric_type": "COSINE", "params": {"nprobe": 10}}
            
            # 构建表达式过滤
            expr = f"kb_id == '{kb_id}'" if kb_id else None
            
            # 执行搜索
            results = self.milvus_collection.search(
                data=[query_embedding],
                anns_field="embedding",
                param=search_params,
                limit=top_k,
                expr=expr,
                output_fields=["content", "doc_id", "chunk_index", "metadata"]
            )
            
            # 处理结果
            formatted_results = []
            for hit in results[0]:
                formatted_results.append({
                    "id": hit.id,
                    "content": hit.entity.get("content"),
                    "doc_id": hit.entity.get("doc_id"),
                    "chunk_index": hit.entity.get("chunk_index"),
                    "score": hit.score,
                    "metadata": hit.entity.get("metadata", {})
                })
            
            logger.info(f"搜索返回 {len(formatted_results)} 个结果")
            return formatted_results
            
        except Exception as e:
            logger.error(f"搜索失败: {str(e)}", exc_info=True)
            raise
    
    async def generate_answer(
        self,
        query: str,
        context: List[Dict[str, Any]],
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        基于检索到的上下文生成答案
        
        Args:
            query: 用户查询
            context: 检索到的上下文
            conversation_history: 对话历史
            
        Returns:
            生成的答案
        """
        try:
            # 构建上下文
            context_text = "\n\n".join([
                f"[来源 {i+1}] {chunk['content']}"
                for i, chunk in enumerate(context)
            ])
            
            # 构建提示词
            prompt = f"""你是一个专业的客服助手。请根据以下知识库内容回答用户的问题。

知识库内容：
{context_text}

用户问题：{query}

请提供准确、专业、友好的回答。如果知识库中没有相关信息，请明确告知用户。

回答："""
            
            # 这里可以集成LLM生成答案
            # 目前返回一个简单的回答作为示例
            if context:
                answer = f"根据知识库内容，{context[0]['content']}"
                if len(context) > 1:
                    answer += f"\n\n另外，{context[1]['content']}"
            else:
                answer = "抱歉，我在知识库中没有找到相关信息。您可以尝试换个问题咨询，或者联系人工客服。"
            
            return answer
            
        except Exception as e:
            logger.error(f"生成答案失败: {str(e)}", exc_info=True)
            return "抱歉，生成答案时出现错误，请稍后再试。"
    
    async def query(
        self,
        request: RAGQueryRequest,
        db: Session
    ) -> RAGQueryResponse:
        """
        执行RAG查询
        
        Args:
            request: RAG查询请求
            db: 数据库会话
            
        Returns:
            RAG查询响应
        """
        try:
            logger.info(f"执行RAG查询: {request.query}")
            
            # 搜索相关文档
            sources = await self.search(
                query=request.query,
                top_k=request.top_k,
                kb_id=str(request.kb_id) if request.kb_id else None
            )
            
            # 生成答案
            answer = await self.generate_answer(
                query=request.query,
                context=sources
            )
            
            # 计算置信度
            confidence = sources[0]['score'] if sources else 0.0
            
            return RAGQueryResponse(
                answer=answer,
                sources=sources,
                confidence=confidence,
                reasoning="基于向量相似度检索和上下文生成"
            )
            
        except Exception as e:
            logger.error(f"RAG查询失败: {str(e)}", exc_info=True)
            raise
    
    async def delete_document(self, doc_id: str):
        """
        删除文档的索引
        
        Args:
            doc_id: 文档ID
        """
        try:
            # 从Milvus删除
            expr = f"doc_id == '{doc_id}'"
            self.milvus_collection.delete(expr)
            logger.info(f"已删除文档 {doc_id} 的向量索引")
            
        except Exception as e:
            logger.error(f"删除文档索引失败: {str(e)}", exc_info=True)
            raise
    
    async def close(self):
        """关闭RAG引擎"""
        try:
            if self.milvus_collection:
                connections.disconnect("default")
                logger.info("Milvus连接已关闭")
        except Exception as e:
            logger.error(f"关闭RAG引擎失败: {str(e)}", exc_info=True)