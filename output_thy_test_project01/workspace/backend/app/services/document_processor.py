from typing import List, Optional
from pathlib import Path
from langchain.text_splitter import RecursiveCharacterTextSplitter
from llama_index.core.node_parser import SentenceSplitter
import pypdf
import markdown
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from loguru import logger
from app.core.config import settings
from app.models.document import DocumentType

class DocumentProcessor:
    """文档处理器"""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=['\n\n', '\n', '。', '！', '？', '.', '!', '?', ' ', '']
        )
        self.node_parser = SentenceSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP
        )
    
    async def parse_document(
        self,
        file_path: str,
        file_type: DocumentType
    ) -> str:
        """解析文档内容"""
        try:
            if file_type == DocumentType.PDF:
                return self._parse_pdf(file_path)
            elif file_type == DocumentType.TXT:
                return self._parse_txt(file_path)
            elif file_type == DocumentType.MD:
                return self._parse_markdown(file_path)
            elif file_type == DocumentType.DOCX:
                return self._parse_docx(file_path)
            elif file_type == DocumentType.HTML:
                return self._parse_html(file_path)
            else:
                raise ValueError(f'不支持的文档类型: {file_type}')
        except Exception as e:
            logger.error(f'文档解析失败: {e}')
            raise
    
    def _parse_pdf(self, file_path: str) -> str:
        """解析PDF文档"""
        text_parts = []
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                for page in pdf_reader.pages:
                    text = page.extract_text()
                    if text.strip():
                        text_parts.append(text)
            return '\n\n'.join(text_parts)
        except Exception as e:
            logger.error(f'PDF解析失败: {e}')
            raise
    
    def _parse_txt(self, file_path: str) -> str:
        """解析TXT文档"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as file:
                    return file.read()
            except Exception as e:
                logger.error(f'TXT解析失败: {e}')
                raise
    
    def _parse_markdown(self, file_path: str) -> str:
        """解析Markdown文档"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            # 移除markdown标记
            html = markdown.markdown(content)
            soup = BeautifulSoup(html, 'html.parser')
            return soup.get_text()
        except Exception as e:
            logger.error(f'Markdown解析失败: {e}')
            raise
    
    def _parse_docx(self, file_path: str) -> str:
        """解析DOCX文档"""
        try:
            doc = DocxDocument(file_path)
            text_parts = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            return '\n\n'.join(text_parts)
        except Exception as e:
            logger.error(f'DOCX解析失败: {e}')
            raise
    
    def _parse_html(self, file_path: str) -> str:
        """解析HTML文档"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            soup = BeautifulSoup(content, 'html.parser')
            # 移除脚本和样式
            for script in soup(['script', 'style']):
                script.decompose()
            return soup.get_text(separator='\n')
        except Exception as e:
            logger.error(f'HTML解析失败: {e}')
            raise
    
    def split_text(self, text: str) -> List[str]:
        """分割文本为块"""
        try:
            chunks = self.text_splitter.split_text(text)
            logger.info(f'文本分割完成，共 {len(chunks)} 个块')
            return chunks
        except Exception as e:
            logger.error(f'文本分割失败: {e}')
            return [text]
    
    def clean_text(self, text: str) -> str:
        """清理文本"""
        # 移除多余空白
        text = ' '.join(text.split())
        # 移除特殊字符
        text = text.replace('\x00', '')
        return text.strip()
    
    def extract_metadata(self, file_path: str) -> dict:
        """提取文档元数据"""
        path = Path(file_path)
        return {
            'filename': path.name,
            'file_size': path.stat().st_size,
            'extension': path.suffix,
            'stem': path.stem
        }