"""
RAG (Retrieval-Augmented Generation) 服务
实现文档向量化、检索和增强生成
"""
from typing import List, Dict, Any, Optional
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain.docstore.document import Document as LangDocument
import chromadb
from loguru import logger
import hashlib
import json

from app.core.config import settings
from app.models.database import DocumentChunk


class RAGService:
    """RAG服务类"""
    
    def __init__(self):
        """初始化RAG服务"""
        # 初始化嵌入模型
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_API_BASE,
            model=settings.OPENAI_EMBEDDING_MODEL
        )
        
        # 初始化向量数据库
        self.chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIRECTORY)
        self.vector_store = Chroma(
            client=self.chroma_client,
            collection_name=settings.COLLECTION_NAME,
            embedding_function=self.embeddings
        )
        
        # 初始化LLM
        self.llm = ChatOpenAI(
            openai_api_key=settings.OPENAI_API_KEY,
            openai_api_base=settings.OPENAI_API_BASE,
            model=settings.OPENAI_MODEL,
            temperature=0.7,
            max_tokens=2000
        )
        
        # 文本分割器
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", "。", "！", "？", ".", "!", "?", " ", ""]
        )
        
        # 创建提示模板
        self.prompt_template = self._create_prompt_template()
        
        logger.info("RAG服务初始化完成")
    
    def _create_prompt_template(self) -> PromptTemplate:
        """创建RAG提示模板"""
        template = """你是一个专业的智能客服助手。请基于以下检索到的知识库内容来回答用户的问题。

知识库内容：
{context}

用户问题：{question}

请遵循以下要求：
1. 首先基于知识库内容回答，如果知识库中没有相关信息，请诚实告知
2. 回答要准确、专业、友好
3. 如果有多个相关信息，请整合后给出全面的回答
4. 可以适当添加示例来说明
5. 保持专业客服的语气和态度

回答："""
        
        return PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )
    
    def generate_doc_id(self, content: str) -> str:
        """生成文档唯一ID"""
        return hashlib.md5(content.encode()).hexdigest()
    
    async def add_document(
        self,
        doc_id: int,
        title: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[str]:
        """
        添加文档到向量数据库
        
        Args:
            doc_id: 文档ID
            title: 文档标题
            content: 文档内容
            metadata: 额外的元数据
            
        Returns:
            生成的chunk ID列表
        """
        try:
            # 分割文档
            chunks = self.text_splitter.split_text(content)
            
            # 创建LangChain文档对象
            documents = []
            chunk_ids = []
            
            for idx, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}_{idx}"
                chunk_ids.append(chunk_id)
                
                doc_metadata = {
                    "doc_id": doc_id,
                    "title": title,
                    "chunk_index": idx,
                    "chunk_id": chunk_id,
                    **(metadata or {})
                }
                
                documents.append(LangDocument(
                    page_content=chunk,
                    metadata=doc_metadata
                ))
            
            # 添加到向量数据库
            self.vector_store.add_documents(
                documents=documents,
                ids=chunk_ids
            )
            
            logger.info(f"成功添加文档 {doc_id}，共 {len(chunks)} 个chunks")
            return chunk_ids
            
        except Exception as e:
            logger.error(f"添加文档失败: {str(e)}")
            raise
    
    async def delete_document(self, doc_id: int) -> bool:
        """
        从向量数据库删除文档
        
        Args:
            doc_id: 文档ID
            
        Returns:
            是否删除成功
        """
        try:
            # 获取该文档的所有chunks
            results = self.vector_store.get(
                where={"doc_id": doc_id}
            )
            
            if results and results.get('ids'):
                # 删除所有chunks
                self.vector_store.delete(ids=results['ids'])
                logger.info(f"成功删除文档 {doc_id}，共 {len(results['ids'])} 个chunks")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"删除文档失败: {str(e)}")
            raise
    
    async def search(
        self,
        query: str,
        top_k: int = None,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        语义搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            filter_dict: 过滤条件
            
        Returns:
            检索结果列表
        """
        try:
            top_k = top_k or settings.TOP_K_RESULTS
            
            # 执行相似度搜索
            results = self.vector_store.similarity_search_with_score(
                query=query,
                k=top_k,
                filter=filter_dict
            )
            
            # 格式化结果
            formatted_results = []
            for doc, score in results:
                formatted_results.append({
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                    "score": float(score),
                    "doc_id": doc.metadata.get("doc_id"),
                    "title": doc.metadata.get("title")
                })
            
            logger.info(f"检索完成，查询: {query}, 结果数: {len(formatted_results)}")
            return formatted_results
            
        except Exception as e:
            logger.error(f"检索失败: {str(e)}")
            raise
    
    async def generate_answer(
        self,
        question: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        top_k: int = None
    ) -> Dict[str, Any]:
        """
        基于RAG生成答案
        
        Args:
            question: 用户问题
            conversation_history: 对话历史
            top_k: 检索的文档数量
            
        Returns:
            生成的答案和相关来源
        """
        try:
            # 1. 检索相关文档
            search_results = await self.search(question, top_k=top_k)
            
            if not search_results:
                return {
                    "answer": "抱歉，我在知识库中没有找到相关信息。您可以尝试换个问题或联系人工客服。",
                    "sources": [],
                    "confidence": 0.0
                }
            
            # 2. 构建上下文
            context = "\n\n".join([
                f"【来源：{result['title']}】\n{result['content']}"
                for result in search_results
            ])
            
            # 3. 使用LLM生成答案
            prompt = self.prompt_template.format(
                context=context,
                question=question
            )
            
            # 如果有对话历史，添加到提示中
            if conversation_history:
                history_text = "\n".join([
                    f"{msg['role']}: {msg['content']}"
                    for msg in conversation_history[-3:]  # 只使用最近3轮对话
                ])
                prompt = f"之前的对话历史：\n{history_text}\n\n{prompt}"
            
            # 调用LLM
            response = self.llm.predict(prompt)
            
            # 4. 计算置信度（基于检索分数）
            confidence = sum(1.0 / (1.0 + result['score']) for result in search_results) / len(search_results)
            confidence = min(confidence, 1.0)  # 确保不超过1.0
            
            # 5. 格式化来源信息
            sources = [
                {
                    "doc_id": result['doc_id'],
                    "title": result['title'],
                    "content": result['content'][:200] + "..." if len(result['content']) > 200 else result['content'],
                    "score": result['score']
                }
                for result in search_results
            ]
            
            logger.info(f"生成答案完成，置信度: {confidence:.2f}")
            
            return {
                "answer": response.strip(),
                "sources": sources,
                "confidence": confidence
            }
            
        except Exception as e:
            logger.error(f"生成答案失败: {str(e)}")
            return {
                "answer": "抱歉，生成答案时出现错误，请稍后重试。",
                "sources": [],
                "confidence": 0.0
            }
    
    async def get_document_count(self) -> int:
        """获取向量数据库中的文档数量"""
        try:
            return self.vector_store._collection.count()
        except Exception as e:
            logger.error(f"获取文档数量失败: {str(e)}")
            return 0
    
    async def health_check(self) -> Dict[str, Any]:
        """健康检查"""
        try:
            doc_count = await self.get_document_count()
            return {
                "status": "healthy",
                "document_count": doc_count,
                "collection_name": settings.COLLECTION_NAME
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }


# 创建全局RAG服务实例
rag_service = RAGService()