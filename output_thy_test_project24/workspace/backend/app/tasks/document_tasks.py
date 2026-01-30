# 文档处理异步任务
from app.celery_app import celery_app
from app.services.rag.rag_service import RAGService
from app.services.graph.graphrag_service import GraphRAGService
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


@celery_app.task(name='process_document')
def process_document_task(file_path: str, knowledge_base_id: int, document_id: int):
    """
    异步处理文档：解析、分块、向量化、构建图谱
    """
    try:
        logger.info(f'开始处理文档: {file_path}')
        
        # 读取文档内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 初始化服务
        rag_service = RAGService()
        graph_service = GraphRAGService()
        
        # 文本分块
        chunks = _chunk_text(content, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        
        # 添加到向量数据库
        documents = [{'content': chunk, 'metadata': {'document_id': document_id}} 
                     for chunk in chunks]
        rag_service.add_documents(documents, knowledge_base_id)
        
        # 构建知识图谱
        if settings.GRAPH_ENABLED:
            graph_service.build_graph_from_text(content, doc_id=str(document_id))
        
        logger.info(f'文档处理完成: {file_path}')
        return {'status': 'success', 'document_id': document_id}
        
    except Exception as e:
        logger.error(f'文档处理失败: {str(e)}')
        return {'status': 'error', 'message': str(e)}


@celery_app.task(name='batch_process_documents')
def batch_process_documents_task(document_ids: list):
    """
    批量处理文档
    """
    results = []
    for doc_id in document_ids:
        result = process_document_task.delay(str(doc_id), 1, doc_id)
        results.append(result.id)
    return {'task_ids': results}


def _chunk_text(text: str, chunk_size: int, overlap: int) -> list:
    """
    文本分块
    """
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap
    return chunks