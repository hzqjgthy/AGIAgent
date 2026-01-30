"""
文档处理服务
负责文档加载、分块、预处理
"""
from typing import List, Dict, Optional
import re
from pathlib import Path
import logging
from ..core.config import settings

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """文档处理器类"""
    
    def __init__(
        self,
        chunk_size: int = None,
        chunk_overlap: int = None
    ):
        """
        初始化文档处理器
        Args:
            chunk_size: 分块大小
            chunk_overlap: 分块重叠大小
        """
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
    
    def load_text_file(self, file_path: str) -> str:
        """
        加载文本文件
        Args:
            file_path: 文件路径
        Returns:
            文件内容
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            logger.info(f'成功加载文件: {file_path}')
            return content
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    content = f.read()
                logger.info(f'成功加载文件(GBK): {file_path}')
                return content
            except Exception as e:
                logger.error(f'加载文件失败: {e}')
                return ''
        except Exception as e:
            logger.error(f'加载文件失败: {e}')
            return ''
    
    def clean_text(self, text: str) -> str:
        """
        清理文本
        Args:
            text: 原始文本
        Returns:
            清理后的文本
        """
        # 移除多余的空白字符
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊字符（保留中英文、数字、标点）
        text = re.sub(r'[^\w\s\u4e00-\u9fff\u3000-\u303f\uff00-\uffef.,!?;:()\[\]{}\"\'-]', '', text)
        return text.strip()
    
    def split_text_into_chunks(
        self,
        text: str,
        metadata: Optional[Dict] = None
    ) -> List[Dict]:
        """
        将文本分割成块
        Args:
            text: 输入文本
            metadata: 元数据
        Returns:
            文档块列表
        """
        chunks = []
        
        # 清理文本
        text = self.clean_text(text)
        
        # 按段落分割
        paragraphs = text.split('\n')
        
        current_chunk = ''
        chunk_index = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            # 如果当前块加上新段落超过大小限制
            if len(current_chunk) + len(para) > self.chunk_size:
                # 保存当前块
                if current_chunk:
                    chunks.append({
                        'content': current_chunk.strip(),
                        'chunk_index': chunk_index,
                        'metadata': {
                            **(metadata or {}),
                            'chunk_size': len(current_chunk)
                        }
                    })
                    chunk_index += 1
                
                # 开始新块（保留重叠部分）
                if self.chunk_overlap > 0 and current_chunk:
                    overlap_text = current_chunk[-self.chunk_overlap:]
                    current_chunk = overlap_text + '\n' + para
                else:
                    current_chunk = para
            else:
                # 添加到当前块
                if current_chunk:
                    current_chunk += '\n' + para
                else:
                    current_chunk = para
        
        # 添加最后一个块
        if current_chunk:
            chunks.append({
                'content': current_chunk.strip(),
                'chunk_index': chunk_index,
                'metadata': {
                    **(metadata or {}),
                    'chunk_size': len(current_chunk)
                }
            })
        
        logger.info(f'文本分割完成，共 {len(chunks)} 个块')
        return chunks
    
    def extract_metadata_from_filename(self, filename: str) -> Dict:
        """
        从文件名提取元数据
        Args:
            filename: 文件名
        Returns:
            元数据字典
        """
        metadata = {
            'filename': filename,
            'file_type': Path(filename).suffix
        }
        
        # 可以添加更多的元数据提取逻辑
        # 例如从文件名中提取日期、分类等
        
        return metadata
    
    def process_document(
        self,
        file_path: str,
        metadata: Optional[Dict] = None
    ) -> List[Dict]:
        """
        处理文档：加载、清理、分块
        Args:
            file_path: 文件路径
            metadata: 额外的元数据
        Returns:
            处理后的文档块列表
        """
        # 加载文档
        content = self.load_text_file(file_path)
        if not content:
            return []
        
        # 提取基础元数据
        file_metadata = self.extract_metadata_from_filename(
            Path(file_path).name
        )
        
        # 合并元数据
        if metadata:
            file_metadata.update(metadata)
        
        # 分块
        chunks = self.split_text_into_chunks(content, file_metadata)
        
        return chunks
    
    def batch_process_documents(
        self,
        file_paths: List[str],
        metadata: Optional[Dict] = None
    ) -> Dict[str, List[Dict]]:
        """
        批量处理文档
        Args:
            file_paths: 文件路径列表
            metadata: 额外的元数据
        Returns:
            文档路径到文档块列表的映射
        """
        results = {}
        
        for file_path in file_paths:
            try:
                chunks = self.process_document(file_path, metadata)
                results[file_path] = chunks
                logger.info(f'处理完成: {file_path}, 生成 {len(chunks)} 个块')
            except Exception as e:
                logger.error(f'处理文件失败 {file_path}: {e}')
                results[file_path] = []
        
        return results


# 全局单例
_document_processor: Optional[DocumentProcessor] = None


def get_document_processor() -> DocumentProcessor:
    """获取文档处理器单例"""
    global _document_processor
    if _document_processor is None:
        _document_processor = DocumentProcessor()
    return _document_processor