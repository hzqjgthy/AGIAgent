"""
文档处理服务
处理各种格式的文档，提取文本内容并进行分块
"""

import os
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """文档处理器"""
    
    def __init__(self):
        """初始化文档处理器"""
        self.chunk_size = 512
        self.chunk_overlap = 50
        
    async def process_document(
        self,
        file_path: str,
        file_type: str,
        title: str,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        处理文档
        
        Args:
            file_path: 文件路径
            file_type: 文件类型
            title: 文档标题
            description: 文档描述
            
        Returns:
            处理结果字典
        """
        try:
            # 根据文件类型提取文本
            content = await self._extract_text(file_path, file_type)
            
            if not content:
                raise ValueError(f"无法从文件中提取文本: {file_path}")
            
            # 文本分块
            chunks = self._split_text(content)
            
            return {
                'title': title,
                'content': content,
                'description': description,
                'chunk_count': len(chunks),
                'chunks': chunks,
                'file_size': os.path.getsize(file_path),
                'processed_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"文档处理失败: {str(e)}", exc_info=True)
            raise
    
    async def _extract_text(self, file_path: str, file_type: str) -> str:
        """
        从文件中提取文本
        
        Args:
            file_path: 文件路径
            file_type: 文件类型
            
        Returns:
            提取的文本内容
        """
        file_type = file_type.lower()
        
        try:
            if file_type == '.txt':
                return self._extract_from_txt(file_path)
            elif file_type == '.md':
                return self._extract_from_txt(file_path)
            elif file_type == '.pdf':
                return self._extract_from_pdf(file_path)
            elif file_type in ['.docx', '.doc']:
                return self._extract_from_docx(file_path)
            elif file_type == '.html':
                return self._extract_from_html(file_path)
            elif file_type == '.json':
                return self._extract_from_json(file_path)
            else:
                raise ValueError(f"不支持的文件类型: {file_type}")
                
        except Exception as e:
            logger.error(f"文本提取失败 ({file_type}): {str(e)}")
            return ""
    
    def _extract_from_txt(self, file_path: str) -> str:
        """从文本文件中提取内容"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except UnicodeDecodeError:
            # 尝试其他编码
            with open(file_path, 'r', encoding='gbk') as f:
                return f.read()
    
    def _extract_from_pdf(self, file_path: str) -> str:
        """从PDF文件中提取内容"""
        try:
            import PyPDF2
            
            text = ""
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
            
            return text.strip()
            
        except ImportError:
            logger.warning("PyPDF2未安装，使用基础文本提取")
            return self._extract_from_txt(file_path)
        except Exception as e:
            logger.error(f"PDF提取失败: {str(e)}")
            return ""
    
    def _extract_from_docx(self, file_path: str) -> str:
        """从Word文档中提取内容"""
        try:
            from docx import Document
            
            doc = Document(file_path)
            text = ""
            
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            # 提取表格
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        text += cell.text + " "
                    text += "\n"
            
            return text.strip()
            
        except ImportError:
            logger.warning("python-docx未安装，使用基础文本提取")
            return self._extract_from_txt(file_path)
        except Exception as e:
            logger.error(f"DOCX提取失败: {str(e)}")
            return ""
    
    def _extract_from_html(self, file_path: str) -> str:
        """从HTML文件中提取内容"""
        try:
            from bs4 import BeautifulSoup
            
            with open(file_path, 'r', encoding='utf-8') as f:
                html = f.read()
            
            soup = BeautifulSoup(html, 'html.parser')
            
            # 移除脚本和样式
            for script in soup(['script', 'style']):
                script.decompose()
            
            # 获取文本
            text = soup.get_text(separator='\n', strip=True)
            
            return text
            
        except ImportError:
            logger.warning("beautifulsoup4未安装，使用基础文本提取")
            return self._extract_from_txt(file_path)
        except Exception as e:
            logger.error(f"HTML提取失败: {str(e)}")
            return ""
    
    def _extract_from_json(self, file_path: str) -> str:
        """从JSON文件中提取内容"""
        try:
            import json
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 转换为字符串
            return json.dumps(data, ensure_ascii=False, indent=2)
            
        except Exception as e:
            logger.error(f"JSON提取失败: {str(e)}")
            return ""
    
    def _split_text(self, text: str) -> List[str]:
        """
        将文本分割成块
        
        Args:
            text: 输入文本
            
        Returns:
            文本块列表
        """
        try:
            from langchain.text_splitter import RecursiveCharacterTextSplitter
            
            text_splitter = RecursiveCharacterTextSplitter(
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap,
                length_function=len,
                separators=["\n\n", "\n", "。", "！", "？", ".", "!", "?", " ", ""]
            )
            
            chunks = text_splitter.split_text(text)
            return chunks
            
        except ImportError:
            # 简单分块实现
            return self._simple_split(text)
    
    def _simple_split(self, text: str) -> List[str]:
        """简单的文本分块实现"""
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + self.chunk_size
            
            # 寻找合适的断点
            if end < text_length:
                # 尝试在段落结尾处断开
                newline_pos = text.rfind('\n', start, end)
                if newline_pos != -1 and newline_pos > start + self.chunk_size // 2:
                    end = newline_pos + 1
                else:
                    # 尝试在句子结尾处断开
                    for sep in ['。', '！', '？', '.', '!', '?']:
                        sep_pos = text.rfind(sep, start, end)
                        if sep_pos != -1 and sep_pos > start + self.chunk_size // 2:
                            end = sep_pos + 1
                            break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - self.chunk_overlap if end > self.chunk_overlap else end
        
        return chunks
    
    def get_supported_formats(self) -> List[str]:
        """获取支持的文件格式列表"""
        return ['.txt', '.md', '.pdf', '.docx', '.doc', '.html', '.json']
    
    def validate_file(self, file_path: str, max_size_mb: int = 10) -> Dict[str, Any]:
        """
        验证文件
        
        Args:
            file_path: 文件路径
            max_size_mb: 最大文件大小（MB）
            
        Returns:
            验证结果
        """
        try:
            if not os.path.exists(file_path):
                return {
                    'valid': False,
                    'error': '文件不存在'
                }
            
            file_size = os.path.getsize(file_path)
            max_size_bytes = max_size_mb * 1024 * 1024
            
            if file_size > max_size_bytes:
                return {
                    'valid': False,
                    'error': f'文件过大（最大 {max_size_mb}MB）'
                }
            
            file_ext = Path(file_path).suffix.lower()
            supported = self.get_supported_formats()
            
            if file_ext not in supported:
                return {
                    'valid': False,
                    'error': f'不支持的文件类型: {file_ext}'
                }
            
            return {
                'valid': True,
                'file_size': file_size,
                'file_type': file_ext
            }
            
        except Exception as e:
            return {
                'valid': False,
                'error': str(e)
            }