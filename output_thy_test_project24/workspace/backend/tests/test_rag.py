"""
RAG服务单元测试
"""

import pytest
from app.services.rag.rag_service import RAGService


@pytest.fixture
def rag_service():
    """创建RAG服务实例"""
    service = RAGService()
    yield service
    # 清理测试数据
    service.clear_collection()


def test_embed_text(rag_service):
    """测试文本嵌入"""
    text = '这是一个测试文本'
    embedding = rag_service.embed_text(text)
    
    assert isinstance(embedding, list)
    assert len(embedding) == 384  # all-MiniLM-L6-v2的维度
    assert all(isinstance(x, float) for x in embedding)


def test_add_documents(rag_service):
    """测试添加文档"""
    documents = [
        {
            'id': '1',
            'content': 'Python是一种高级编程语言',
            'metadata': {'source': 'test1.txt'}
        },
        {
            'id': '2',
            'content': 'FastAPI是现代Python Web框架',
            'metadata': {'source': 'test2.txt'}
        }
    ]
    
    ids = rag_service.add_documents(documents, knowledge_base_id=1)
    
    assert len(ids) == 2
    assert '1' in str(ids)


def test_search(rag_service):
    """测试向量检索"""
    # 先添加文档
    documents = [
        {
            'id': 'search_1',
            'content': '人工智能是计算机科学的一个分支',
            'metadata': {'source': 'ai.txt'}
        },
        {
            'id': 'search_2',
            'content': '机器学习是人工智能的子领域',
            'metadata': {'source': 'ml.txt'}
        }
    ]
    
    rag_service.add_documents(documents, knowledge_base_id=1)
    
    # 执行搜索
    results = rag_service.search('人工智能相关技术', top_k=2)
    
    assert isinstance(results, list)
    assert len(results) <= 2
    if len(results) > 0:
        assert 'content' in results[0]
        assert 'score' in results[0]


def test_update_document(rag_service):
    """测试更新文档"""
    # 添加文档
    documents = [{
        'id': 'update_1',
        'content': '原始内容',
        'metadata': {'source': 'test.txt'}
    }]
    rag_service.add_documents(documents, knowledge_base_id=1)
    
    # 更新文档
    success = rag_service.update_document(
        document_id='1_update_1',
        content='更新后的内容',
        metadata={'source': 'updated.txt'}
    )
    
    assert success is True


def test_get_collection_stats(rag_service):
    """测试获取统计信息"""
    stats = rag_service.get_collection_stats()
    
    assert isinstance(stats, dict)
    assert 'total_documents' in stats
    assert 'embedding_dimension' in stats
    assert stats['embedding_dimension'] == 384


@pytest.mark.asyncio
async def test_rag_integration():
    """集成测试：完整的RAG流程"""
    service = RAGService()
    
    # 1. 添加文档
    docs = [{
        'id': 'int_test_1',
        'content': 'RAG是检索增强生成技术，结合了检索和生成的优势',
        'metadata': {'source': 'rag.txt'}
    }]
    service.add_documents(docs, knowledge_base_id=1)
    
    # 2. 搜索
    results = service.search('什么是RAG', top_k=1)
    
    # 3. 验证
    assert len(results) > 0
    assert 'RAG' in results[0]['content'] or '检索' in results[0]['content']
    
    # 清理
    service.clear_collection()