"""
文档处理服务 - 文档解析、分块、向量化
"""

from typing import List, Dict, Any, Optional
from pathlib import Path
import hashlib
from loguru import logger

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    PyPDFLoader,
    Docx2txtLoader,
    UnstructuredPowerPointLoader,
    UnstructuredMarkdownLoader,
    TextLoader
)

from app.core.config import settings


class DocumentProcessor:
    """文档处理器"""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=['\n\n', '\n', '。', '！', '？', '.', '!', '?', ' ', '']
        )
        
        self.supported_formats = {
            '.pdf': PyPDFLoader,
            '.docx': Docx2txtLoader,
            '.doc': Docx2txtLoader,
            '.txt': TextLoader,
            '.md': UnstructuredMarkdownLoader,
            '.pptx': UnstructuredPowerPointLoader,
        }
    
    async def load_document(self, file_path: str) -> List[Dict[str, Any]]:
        """加载文档"""
        try:
            path = Path(file_path)
            
            if not path.exists():
                raise FileNotFoundError(f'文件不存在: {file_path}')
            
            file_extension = path.suffix.lower()
            
            if file_extension not in self.supported_formats:
                raise ValueError(f'不支持的文件格式: {file_extension}')
            
            # 使用对应的加载器
            loader_class = self.supported_formats[file_extension]
            loader = loader_class(str(path))
            documents = loader.load()
            
            logger.info(f'✅ 成功加载文档: {file_path}, 页数/部分数: {len(documents)}')
            
            return documents
            
        except Exception as e:
            logger.error(f'❌ 加载文档失败: {str(e)}')
            raise
    
    async def split_documents(
        self,
        documents: List[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """分割文档"""
        try:
            chunks = []
            
            for doc in documents:
                # 分割文档
                split_docs = self.text_splitter.split_documents([doc])
                
                for i, chunk in enumerate(split_docs):
                    # 生成chunk ID
                    chunk_content = chunk.page_content
                    chunk_id = self._generate_chunk_id(chunk_content, metadata.get('document_id', ''))
                    
                    # 准备元数据
                    chunk_metadata = {
                        'chunk_id': chunk_id,
                        'chunk_index': i,
                        'source': metadata.get('filename', '') if metadata else '',
                        'document_id': metadata.get('document_id', '') if metadata else '',
                        'file_type': metadata.get('file_type', '') if metadata else '',
                        **(metadata or {})
                    }
                    
                    chunks.append({
                        'content': chunk_content,
                        'metadata': chunk_metadata,
                        'id': chunk_id
                    })
            
            logger.info(f'✅ 文档分割完成，共 {len(chunks)} 个分块')
            return chunks
            
        except Exception as e:
            logger.error(f'❌ 文档分割失败: {str(e)}')
            raise
    
    def _generate_chunk_id(self, content: str, document_id: str) -> str:
        """生成chunk唯一ID"""
        content_hash = hashlib.md5(content.encode()).hexdigest()[:12]
        return f'{document_id}_{content_hash}'
    
    async def extract_metadata(self, file_path: str) -> Dict[str, Any]:
        """提取文档元数据"""
        try:
            path = Path(file_path)
            
            metadata = {
                'filename': path.name,
                'file_size': path.stat().st_size,
                'file_type': path.suffix.lower()[1:],
                'file_path': str(path)
            }
            
            return metadata
            
        except Exception as e:
            logger.error(f'❌ 提取元数据失败: {str(e)}')
            return {}
    
    async def process_document(
        self,
        file_path: str,
        document_id: int
    ) -> List[Dict[str, Any]]:
        """处理文档的完整流程"""
        try:
            # 加载文档
            documents = await self.load_document(file_path)
            
            # 提取元数据
            metadata = await self.extract_metadata(file_path)
            metadata['document_id'] = str(document_id)
            
            # 分割文档
            chunks = await self.split_documents(documents, metadata)
            
            logger.info(f'✅ 文档处理完成: {len(chunks)} 个分块')
            return chunks
            
        except Exception as e:
            logger.error(f'❌ 文档处理失败: {str(e)}')
            raise


# 单例实例
document_processor = DocumentProcessor()