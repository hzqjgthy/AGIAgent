from typing import List, Dict, Any, Optional
from pathlib import Path
import pypdf
import pdfplumber
from docx import Document as DocxDocument
from loguru import logger
import re
from app.core.config import settings

class DocumentProcessor:
    """文档处理器"""
    
    def __init__(self):
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
    
    def extract_text_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        从PDF文件提取文本
        
        Args:
            file_path: PDF文件路径
            
        Returns:
            包含文本和元数据的字典
        """
        try:
            text_content = []
            metadata = {
                'page_count': 0,
                'author': '',
                'title': '',
                'subject': '',
                'keywords': ''
            }
            
            # 使用pypdf提取元数据和文本
            with open(file_path, 'rb') as file:
                pdf_reader = pypdf.PdfReader(file)
                
                # 提取元数据
                if pdf_reader.metadata:
                    metadata['author'] = pdf_reader.metadata.get('/Author', '')
                    metadata['title'] = pdf_reader.metadata.get('/Title', '')
                    metadata['subject'] = pdf_reader.metadata.get('/Subject', '')
                    metadata['keywords'] = pdf_reader.metadata.get('/Keywords', '')
                
                metadata['page_count'] = len(pdf_reader.pages)
                
                # 逐页提取文本
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text_content.append({
                                'page': page_num + 1,
                                'text': page_text
                            })
                    except Exception as e:
                        logger.warning(f'Failed to extract text from page {page_num + 1}: {str(e)}')
            
            full_text = '\n\n'.join([page['text'] for page in text_content])
            metadata['word_count'] = len(full_text.split())
            
            logger.info(f'✅ Extracted text from PDF: {file_path}')
            return {
                'text': full_text,
                'pages': text_content,
                'metadata': metadata
            }
        except Exception as e:
            logger.error(f'❌ Failed to process PDF: {str(e)}')
            raise
    
    def extract_text_from_docx(self, file_path: str) -> Dict[str, Any]:
        """
        从DOCX文件提取文本
        
        Args:
            file_path: DOCX文件路径
            
        Returns:
            包含文本和元数据的字典
        """
        try:
            doc = DocxDocument(file_path)
            
            # 提取段落文本
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            full_text = '\n\n'.join(paragraphs)
            
            # 提取元数据
            metadata = {
                'author': doc.core_properties.author or '',
                'title': doc.core_properties.title or '',
                'subject': doc.core_properties.subject or '',
                'keywords': doc.core_properties.keywords or '',
                'word_count': len(full_text.split()),
                'paragraph_count': len(paragraphs)
            }
            
            logger.info(f'✅ Extracted text from DOCX: {file_path}')
            return {
                'text': full_text,
                'paragraphs': paragraphs,
                'metadata': metadata
            }
        except Exception as e:
            logger.error(f'❌ Failed to process DOCX: {str(e)}')
            raise
    
    def extract_text_from_txt(self, file_path: str) -> Dict[str, Any]:
        """
        从TXT文件提取文本
        
        Args:
            file_path: TXT文件路径
            
        Returns:
            包含文本和元数据的字典
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            metadata = {
                'word_count': len(text.split()),
                'char_count': len(text)
            }
            
            logger.info(f'✅ Extracted text from TXT: {file_path}')
            return {
                'text': text,
                'metadata': metadata
            }
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    text = f.read()
                
                metadata = {
                    'word_count': len(text.split()),
                    'char_count': len(text)
                }
                
                return {
                    'text': text,
                    'metadata': metadata
                }
            except Exception as e:
                logger.error(f'❌ Failed to process TXT with multiple encodings: {str(e)}')
                raise
        except Exception as e:
            logger.error(f'❌ Failed to process TXT: {str(e)}')
            raise
    
    def process_document(self, file_path: str, file_type: str) -> Dict[str, Any]:
        """
        处理文档（自动识别类型）
        
        Args:
            file_path: 文件路径
            file_type: 文件类型
            
        Returns:
            处理后的文档内容
        """
        file_type = file_type.lower()
        
        if file_type == 'pdf':
            return self.extract_text_from_pdf(file_path)
        elif file_type in ['docx', 'doc']:
            return self.extract_text_from_docx(file_path)
        elif file_type == 'txt':
            return self.extract_text_from_txt(file_path)
        else:
            raise ValueError(f'Unsupported file type: {file_type}')
    
    def chunk_text(
        self,
        text: str,
        chunk_size: Optional[int] = None,
        chunk_overlap: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        将文本分割成块
        
        Args:
            text: 要分割的文本
            chunk_size: 块大小（字符数）
            chunk_overlap: 块重叠大小
            
        Returns:
            文本块列表
        """
        chunk_size = chunk_size or self.chunk_size
        chunk_overlap = chunk_overlap or self.chunk_overlap
        
        chunks = []
        start = 0
        chunk_index = 0
        
        # 清理文本
        text = re.sub(r'\s+', ' ', text).strip()
        
        while start < len(text):
            end = start + chunk_size
            
            # 如果不是最后一块，尝试在句子边界分割
            if end < len(text):
                # 寻找最近的句号、问号、感叹号
                for sep in ['. ', '? ', '! ', '。', '？', '！', '\n']:
                    last_sep = text.rfind(sep, start, end)
                    if last_sep != -1:
                        end = last_sep + len(sep)
                        break
            
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunks.append({
                    'index': chunk_index,
                    'content': chunk_text,
                    'start_char': start,
                    'end_char': end,
                    'token_count': len(chunk_text.split())
                })
                chunk_index += 1
            
            start = end - chunk_overlap
        
        logger.info(f'✅ Split text into {len(chunks)} chunks')
        return chunks
    
    def clean_text(self, text: str) -> str:
        """
        清理文本
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        # 移除多余的空白
        text = re.sub(r'\s+', ' ', text)
        
        # 移除特殊字符（保留中文、英文、数字和常用标点）
        text = re.sub(r'[^\w\s\u4e00-\u9fff，。！？；：""''（）《》\-\.\,\!\?\;\:\\"\'\(\)]', '', text)
        
        return text.strip()

# 创建全局单例
_document_processor = None

def get_document_processor() -> DocumentProcessor:
    """获取文档处理器单例"""
    global _document_processor
    if _document_processor is None:
        _document_processor = DocumentProcessor()
    return _document_processor