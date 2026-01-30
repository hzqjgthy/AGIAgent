import pytest
from app.services.rag.base import RAGService
from app.core.config import settings

@pytest.mark.asyncio
async def test_rag_service_initialization():
    """测试RAG服务初始化"""
    rag_service = RAGService()
    assert rag_service is not None
    assert rag_service.llm is not None
    assert rag_service.embed_model is not None

@pytest.mark.asyncio
async def test_rag_service_query(tmp_path):
    """测试RAG查询功能"""
    rag_service = RAGService()
    
    # 创建临时测试文档
    test_file = tmp_path / 'test.txt'
    test_file.write_text('RAG是一种结合检索和生成的技术。GraphRAG在此基础上增加了知识图谱。')
    
    # 索引文档
    await rag_service.index_document(str(test_file), doc_id='test_001')
    
    # 查询测试
    response = await rag_service.query('什么是RAG？')
    assert response is not None
    assert 'answer' in response
    assert len(response['answer']) > 0

@pytest.mark.asyncio
async def test_rag_service_hybrid_search(tmp_path):
    """测试混合检索功能"""
    rag_service = RAGService()
    
    # 创建测试文档
    test_file = tmp_path / 'hybrid_test.txt'
    test_file.write_text(
        '人工智能和机器学习是相关但不同的概念。'
        'AI是更广泛的领域，而机器学习是AI的子集。'
        '深度学习又是机器学习的一个分支。'
    )
    
    # 索引文档
    await rag_service.index_document(str(test_file), doc_id='test_002')
    
    # 混合检索测试
    results = await rag_service.hybrid_search('机器学习与AI的关系', top_k=3)
    assert results is not None
    assert len(results) > 0

@pytest.mark.asyncio
async def test_rag_service_document_deletion(tmp_path):
    """测试文档删除功能"""
    rag_service = RAGService()
    
    # 创建并索引文档
    test_file = tmp_path / 'delete_test.txt'
    test_file.write_text('这个文档将被删除测试。')
    
    await rag_service.index_document(str(test_file), doc_id='test_003')
    
    # 删除文档
    success = await rag_service.delete_document('test_003')
    assert success is True

@pytest.mark.asyncio
async def test_rag_service_batch_indexing(tmp_path):
    """测试批量索引功能"""
    rag_service = RAGService()
    
    # 创建多个测试文档
    files = []
    for i in range(3):
        test_file = tmp_path / f'batch_test_{i}.txt'
        test_file.write_text(f'批量测试文档 {i} 的内容。')
        files.append(str(test_file))
    
    # 批量索引
    for file_path in files:
        await rag_service.index_document(file_path)
    
    # 验证索引结果
    response = await rag_service.query('批量测试')
    assert response is not None

@pytest.mark.asyncio
async def test_rag_service_empty_query(tmp_path):
    """测试空查询处理"""
    rag_service = RAGService()
    
    # 先索引一个文档
    test_file = tmp_path / 'empty_query_test.txt'
    test_file.write_text('测试空查询。')
    await rag_service.index_document(str(test_file))
    
    # 空查询应该返回友好提示
    response = await rag_service.query('')
    assert response is not None
    assert 'answer' in response