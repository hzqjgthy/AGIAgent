"""
文档处理器
负责文档加载、分块和预处理
"""
from typing import List, Dict, Any, Optional
import os
from pathlib import Path
import logging
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.document_loaders import (
    PyPDFLoader,
    TextLoader,
    UnstructuredMarkdownLoader,
    UnstructuredWordDocumentLoader,
    UnstructuredCSVLoader
)
from langchain.schema import Document
from ...core.config import settings

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """文档处理器类"""
    
    def __init__(self):
        """初始化文档处理器"""
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", "。", "！", "？", ".", "!", "?", " ", ""]
        )
        
        # 支持的文件类型加载器
        self.loaders = {
            '.pdf': PyPDFLoader,
            '.txt': TextLoader,
            '.md': UnstructuredMarkdownLoader,
            '.docx': UnstructuredWordDocumentLoader,
            '.csv': UnstructuredCSVLoader,
        }
    
    def load_document(self, file_path: str) -> List[Document]:
        """
        加载文档
        
        Args:
            file_path: 文件路径
            
        Returns:
            文档列表
        """
        try:
            file_extension = Path(file_path).suffix.lower()
            
            if file_extension not in self.loaders:
                raise ValueError(f"不支持的文件类型: {file_extension}")
            
            loader_class = self.loaders[file_extension]
            loader = loader_class(file_path)
            documents = loader.load()
            
            logger.info(f"成功加载文档: {file_path}, 页数/段落数: {len(documents)}")
            return documents
            
        except Exception as e:
            logger.error(f"加载文档失败 {file_path}: {str(e)}")
            raise
    
    def split_documents(
        self,
        documents: List[Document],
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Document]:
        """
        分割文档
        
        Args:
            documents: 文档列表
            metadata: 额外的元数据
            
        Returns:
            分割后的文档块列表
        """
        try:
            # 添加元数据
            if metadata:
                for doc in documents:
                    doc.metadata.update(metadata)
            
            # 分割文档
            chunks = self.text_splitter.split_documents(documents)
            
            # 为每个块添加索引
            for idx, chunk in enumerate(chunks):
                chunk.metadata['chunk_index'] = idx
                chunk.metadata['chunk_total'] = len(chunks)
            
            logger.info(f"文档分割完成，共生成 {len(chunks)} 个块")
            return chunks
            
        except Exception as e:
            logger.error(f"文档分割失败: {str(e)}")
            raise
    
    def process_document(
        self,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        处理文档：加载和分割
        
        Args:
            file_path: 文件路径
            metadata: 元数据
            
        Returns:
            处理后的文档块列表
        """
        # 加载文档
        documents = self.load_document(file_path)
        
        # 分割文档
        chunks = self.split_documents(documents, metadata)
        
        # 转换为字典格式
        processed_chunks = []
        for chunk in chunks:
            processed_chunks.append({
                'content': chunk.page_content,
                'metadata': chunk.metadata
            })
        
        return processed_chunks
    
    def extract_text_from_content(self, content: str) -> List[str]:
        """
        从文本内容中提取和分割
        
        Args:
            content: 文本内容
            
        Returns:
            分割后的文本块列表
        """
        try:
            # 创建临时文档
            doc = Document(page_content=content, metadata={})
            
            # 分割
            chunks = self.text_splitter.split_documents([doc])
            
            # 提取内容
            texts = [chunk.page_content for chunk in chunks]
            
            logger.info(f"文本分割完成，共生成 {len(texts)} 个块")
            return texts
            
        except Exception as e:
            logger.error(f"文本分割失败: {str(e)}")
            raise
    
    def clean_text(self, text: str) -> str:
        """
        清理文本
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        # 移除多余的空白
        text = ' '.join(text.split())
        
        # 移除特殊字符（保留中英文、数字、常用标点）
        # 这里可以根据需要调整
        
        return text.strip()
    
    def create_metadata(
        self,
        filename: str,
        document_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        创建文档元数据
        
        Args:
            filename: 文件名
            document_id: 文档ID
            **kwargs: 额外的元数据
            
        Returns:
            元数据字典
        """
        metadata = {
            'filename': filename,
            'document_id': document_id,
            'file_type': Path(filename).suffix.lower(),
        }
        metadata.update(kwargs)
        return metadata


# 创建全局文档处理器实例
document_processor = DocumentProcessor()