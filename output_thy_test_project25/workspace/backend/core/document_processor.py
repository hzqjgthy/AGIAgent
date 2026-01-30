from typing import List, Dict, Any, Optional
from pathlib import Path
from loguru import logger
import os
from langchain.docstore.document import Document as LangchainDocument

# 导入文档解析库
try:
    from pypdf import PdfReader
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    from docx import Document as DocxDocument
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

class DocumentProcessor:
    '''文档处理器 - 负责文档的解析和处理'''
    
    def __init__(self, upload_dir: str = './uploads'):
        '''初始化文档处理器
        
        Args:
            upload_dir: 文件上传目录
        '''
        self.upload_dir = upload_dir
        os.makedirs(upload_dir, exist_ok=True)
        logger.info('文档处理器初始化完成')
    
    async def process_document(
        self,
        file_path: str,
        filename: str
    ) -> Dict[str, Any]:
        '''处理文档
        
        Args:
            file_path: 文件路径
            filename: 文件名
            
        Returns:
            处理结果，包含文本和元数据
        '''
        try:
            file_ext = Path(filename).suffix.lower()
            
            if file_ext == '.pdf':
                text = await self._parse_pdf(file_path)
            elif file_ext in ['.docx', '.doc']:
                text = await self._parse_docx(file_path)
            elif file_ext in ['.txt', '.md']:
                text = await self._parse_text(file_path)
            else:
                raise ValueError(f'不支持的文件类型: {file_ext}')
            
            if not text or len(text.strip()) == 0:
                raise ValueError('文档内容为空')
            
            result = {
                'text': text,
                'filename': filename,
                'file_type': file_ext,
                'char_count': len(text),
                'success': True
            }
            
            logger.info(f'文档处理成功: {filename}, 字符数: {len(text)}')
            return result
            
        except Exception as e:
            logger.error(f'文档处理失败: {str(e)}')
            return {
                'text': '',
                'filename': filename,
                'success': False,
                'error': str(e)
            }
    
    async def _parse_pdf(self, file_path: str) -> str:
        '''解析PDF文件
        
        Args:
            file_path: PDF文件路径
            
        Returns:
            提取的文本
        '''
        if not PDF_AVAILABLE:
            raise ImportError('pypdf未安装')
        
        try:
            reader = PdfReader(file_path)
            text = ''
            
            for page in reader.pages:
                text += page.extract_text() + '\n'
            
            return text.strip()
            
        except Exception as e:
            logger.error(f'PDF解析失败: {str(e)}')
            raise
    
    async def _parse_docx(self, file_path: str) -> str:
        '''解析DOCX文件
        
        Args:
            file_path: DOCX文件路径
            
        Returns:
            提取的文本
        '''
        if not DOCX_AVAILABLE:
            raise ImportError('python-docx未安装')
        
        try:
            doc = DocxDocument(file_path)
            text = ''
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + '\n'
            
            return text.strip()
            
        except Exception as e:
            logger.error(f'DOCX解析失败: {str(e)}')
            raise
    
    async def _parse_text(self, file_path: str) -> str:
        '''解析文本文件
        
        Args:
            file_path: 文本文件路径
            
        Returns:
            文本内容
        '''
        try:
            # 尝试多种编码
            encodings = ['utf-8', 'gbk', 'gb2312', 'latin-1']
            
            for encoding in encodings:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        return f.read()
                except UnicodeDecodeError:
                    continue
            
            raise ValueError('无法解码文件')
            
        except Exception as e:
            logger.error(f'文本解析失败: {str(e)}')
            raise
    
    def create_chunks(
        self,
        text: str,
        chunk_size: int = 512,
        chunk_overlap: int = 50
    ) -> List[str]:
        '''将文本分割成块
        
        Args:
            text: 输入文本
            chunk_size: 块大小
            chunk_overlap: 重叠大小
            
        Returns:
            文本块列表
        '''
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + chunk_size
            
            # 如果不是最后一块，尝试在句子边界处分割
            if end < text_length:
                # 寻找最近的句子结束符
                for sep in ['。', '！', '？', '\n', '.', '!', '?']:
                    sep_pos = text.rfind(sep, start, end)
                    if sep_pos != -1:
                        end = sep_pos + 1
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - chunk_overlap
        
        return chunks
    
    async def save_file(self, file_content: bytes, filename: str) -> str:
        '''保存上传的文件
        
        Args:
            file_content: 文件内容
            filename: 文件名
            
        Returns:
            保存的文件路径
        '''
        file_path = os.path.join(self.upload_dir, filename)
        
        # 确保文件名唯一
        counter = 1
        while os.path.exists(file_path):
            name, ext = os.path.splitext(filename)
            file_path = os.path.join(self.upload_dir, f'{name}_{counter}{ext}')
            counter += 1
        
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        logger.info(f'文件保存成功: {file_path}')
        return file_path

# 创建全局实例
document_processor = DocumentProcessor()