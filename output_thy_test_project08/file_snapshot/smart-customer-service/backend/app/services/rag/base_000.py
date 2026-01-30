"""
RAG基础服务 - 向量检索
"""
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings as ChromaSettings
from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.llms.openai import OpenAI
from llama_index.core import Settings
from llama_index.core.node_parser import SentenceSplitter
from llama_index.readers.file import SimpleDirectoryReader
from ...core.config import settings


class RAGService:
    """RAG服务类"""
    
    def __init__(self):
        """初始化RAG服务"""
        # 初始化ChromaDB
        self.chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR
        )
        
        # 配置嵌入模型
        if settings.USE_OLLAMA:
            # 使用Ollama的本地嵌入模型
            from llama_index.embeddings.ollama import OllamaEmbedding
            Settings.embed_model = OllamaEmbedding(
                model_name="nomic-embed-text",
                base_url=settings.OLLAMA_HOST
            )
        else:
            # 使用OpenAI嵌入
            Settings.embed_model = OpenAIEmbedding(
                api_key=settings.OPENAI_API_KEY,
                api_base=settings.OPENAI_API_BASE
            )
        
        # 配置LLM
        if settings.USE_OLLAMA:
            from llama_index.llms.ollama import Ollama
            Settings.llm = Ollama(
                model=settings.OLLAMA_MODEL,
                base_url=settings.OLLAMA_HOST,
                request_timeout=120.0
            )
        else:
            Settings.llm = OpenAI(
                api_key=settings.OPENAI_API_KEY,
                api_base=settings.OPENAI_API_BASE,
                model=settings.OPENAI_MODEL,
                temperature=settings.TEMPERATURE
            )
        
        # 配置节点解析器
        Settings.node_parser = SentenceSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP
        )
        
        self.indexes: Dict[str, VectorStoreIndex] = {}
    
    def create_collection(self, collection_name: str) -> ChromaVectorStore:
        """创建或获取ChromaDB集合"""
        try:
            collection = self.chroma_client.get_collection(collection_name)
        except:
            collection = self.chroma_client.create_collection(
                name=collection_name,
                metadata={"hnsw:space": "cosine"}
            )
        
        vector_store = ChromaVectorStore(chroma_collection=collection)
        return vector_store
    
    async def index_document(
        self,
        file_path: str,
        collection_name: str = "default",
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """
        索引文档到向量数据库
        
        Args:
            file_path: 文档路径
            collection_name: 集合名称
            metadata: 元数据
            
        Returns:
            文档ID列表
        """
        # 创建或获取向量存储
        vector_store = self.create_collection(collection_name)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        
        # 读取文档
        documents = SimpleDirectoryReader(
            input_files=[file_path]
        ).load_data()
        
        # 添加元数据
        if metadata:
            for doc in documents:
                doc.metadata.update(metadata)
        
        # 创建索引
        index = VectorStoreIndex.from_documents(
            documents,
            storage_context=storage_context,
            show_progress=True
        )
        
        self.indexes[collection_name] = index
        
        return [doc.doc_id for doc in documents]
    
    async def query(
        self,
        query_text: str,
        collection_name: str = "default",
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        查询向量数据库
        
        Args:
            query_text: 查询文本
            collection_name: 集合名称
            top_k: 返回前K个结果
            filters: 过滤条件
            
        Returns:
            查询结果
        """
        # 获取索引
        if collection_name not in self.indexes:
            vector_store = self.create_collection(collection_name)
            storage_context = StorageContext.from_defaults(vector_store=vector_store)
            self.indexes[collection_name] = VectorStoreIndex.from_vector_store(
                vector_store=vector_store,
                storage_context=storage_context
            )
        
        index = self.indexes[collection_name]
        
        # 创建查询引擎
        query_engine = index.as_query_engine(
            similarity_top_k=top_k,
            filters=filters
        )
        
        # 执行查询
        response = query_engine.query(query_text)
        
        return {
            'answer': str(response),
            'source_nodes': [
                {
                    'text': node.node.get_content(),
                    'score': node.score,
                    'metadata': node.node.metadata
                }
                for node in response.source_nodes
            ]
        }
    
    async def hybrid_search(
        self,
        query_text: str,
        collection_name: str = "default",
        top_k: int = 5,
        alpha: float = 0.5
    ) -> Dict[str, Any]:
        """
        混合检索 - 结合关键词和语义搜索
        
        Args:
            query_text: 查询文本
            collection_name: 集合名称
            top_k: 返回前K个结果
            alpha: 语义搜索权重(0-1)
            
        Returns:
            检索结果
        """
        # 使用自动合并检索器
        from llama_index.core.retrievers import QueryFusionRetriever
        from llama_index.core.query_engine import RetrieverQueryEngine
        
        vector_store = self.create_collection(collection_name)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        index = VectorStoreIndex.from_vector_store(
            vector_store=vector_store,
            storage_context=storage_context
        )
        
        # 创建基础检索器
        base_retriever = index.as_retriever(similarity_top_k=top_k * 2)
        
        # 创建融合检索器
        fusion_retriever = QueryFusionRetriever(
            retrievers=[base_retriever],
            similarity_top_k=top_k,
            num_queries=4,  # 生成的查询数量
            mode="reciprocal_rerank"
        )
        
        # 创建查询引擎
        query_engine = RetrieverQueryEngine.from_args(
            retriever=fusion_retriever
        )
        
        # 执行查询
        response = query_engine.query(query_text)
        
        return {
            'answer': str(response),
            'source_nodes': [
                {
                    'text': node.node.get_content(),
                    'score': node.score,
                    'metadata': node.node.metadata
                }
                for node in response.source_nodes
            ],
            'mode': 'hybrid_search'
        }
    
    def delete_collection(self, collection_name: str) -> bool:
        """删除集合"""
        try:
            self.chroma_client.delete_collection(collection_name)
            if collection_name in self.indexes:
                del self.indexes[collection_name]
            return True
        except Exception as e:
            print(f"删除集合失败: {e}")
            return False


# 创建全局RAG服务实例
rag_service = RAGService()