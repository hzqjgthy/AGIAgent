import pytest
from httpx import AsyncClient
import io

@pytest.mark.asyncio
async def test_get_stats(client: AsyncClient):
    """测试获取统计信息"""
    response = await client.get('/api/knowledge/stats')
    assert response.status_code == 200
    data = response.json()
    assert 'total_documents' in data
    assert 'total_chunks' in data
    assert 'processing_documents' in data
    assert 'completed_documents' in data

@pytest.mark.asyncio
async def test_get_graph_stats(client: AsyncClient):
    """测试获取图谱统计"""
    response = await client.get('/api/knowledge/graph/stats')
    assert response.status_code == 200
    data = response.json()
    assert 'entity_types' in data
    assert 'relation_types' in data
    assert 'total_entities' in data
    assert 'total_relations' in data

@pytest.mark.asyncio
async def test_upload_document(client: AsyncClient):
    """测试上传文档"""
    # 创建模拟文件
    file_content = b'This is a test document about RAG and GraphRAG technologies.'
    files = {
        'file': ('test.txt', io.BytesIO(file_content), 'text/plain')
    }
    data = {
        'title': '测试文档',
        'description': '这是一个测试文档',
        'category': '测试'
    }
    
    response = await client.post(
        '/api/knowledge/upload',
        files=files,
        data=data
    )
    
    assert response.status_code == 200
    result = response.json()
    assert 'document_id' in result
    assert result['filename'] == 'test.txt'
    assert result['status'] in ['processing', 'completed']

@pytest.mark.asyncio
async def test_upload_document_invalid_format(client: AsyncClient):
    """测试上传无效格式文件"""
    file_content = b'Invalid file content'
    files = {
        'file': ('test.exe', io.BytesIO(file_content), 'application/x-msdownload')
    }
    data = {
        'title': '无效文件',
        'description': '这是一个无效的文件'
    }
    
    response = await client.post(
        '/api/knowledge/upload',
        files=files,
        data=data
    )
    
    assert response.status_code == 400

@pytest.mark.asyncio
async def test_get_documents(client: AsyncClient):
    """测试获取文档列表"""
    response = await client.get('/api/knowledge/documents')
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)

@pytest.mark.asyncio
async def test_get_document_detail(client: AsyncClient):
    """测试获取文档详情"""
    # 先上传一个文档
    file_content = b'Detailed test document content.'
    files = {
        'file': ('detail_test.txt', io.BytesIO(file_content), 'text/plain')
    }
    data = {
        'title': '详情测试文档',
        'description': '用于测试详情接口的文档'
    }
    
    upload_response = await client.post(
        '/api/knowledge/upload',
        files=files,
        data=data
    )
    document_id = upload_response.json()['document_id']
    
    # 获取详情
    response = await client.get(f'/api/knowledge/documents/{document_id}')
    assert response.status_code == 200
    result = response.json()
    assert result['id'] == document_id
    assert result['title'] == '详情测试文档'

@pytest.mark.asyncio
async def test_delete_document(client: AsyncClient):
    """测试删除文档"""
    # 先上传一个文档
    file_content = b'Document to be deleted.'
    files = {
        'file': ('delete_test.txt', io.BytesIO(file_content), 'text/plain')
    }
    data = {
        'title': '待删除文档',
        'description': '这个文档将被删除'
    }
    
    upload_response = await client.post(
        '/api/knowledge/upload',
        files=files,
        data=data
    )
    document_id = upload_response.json()['document_id']
    
    # 删除文档
    response = await client.delete(f'/api/knowledge/documents/{document_id}')
    assert response.status_code == 200
    
    # 验证删除
    get_response = await client.get(f'/api/knowledge/documents/{document_id}')
    assert get_response.status_code == 404

@pytest.mark.asyncio
async def test_search_knowledge(client: AsyncClient):
    """测试知识搜索"""
    # 先上传文档
    file_content = b'RAG is a technique that combines retrieval and generation. GraphRAG adds knowledge graph capabilities.'
    files = {
        'file': ('search_test.txt', io.BytesIO(file_content), 'text/plain')
    }
    data = {
        'title': '搜索测试文档',
        'description': '用于测试搜索功能'
    }
    
    await client.post(
        '/api/knowledge/upload',
        files=files,
        data=data
    )
    
    # 等待文档处理
    import asyncio
    await asyncio.sleep(2)
    
    # 搜索
    response = await client.get('/api/knowledge/search', params={
        'query': 'RAG',
        'top_k': 3
    })
    
    assert response.status_code == 200
    results = response.json()
    assert isinstance(results, list)

@pytest.mark.asyncio
async def test_upload_large_file(client: AsyncClient):
    """测试上传大文件"""
    # 创建超过限制的文件
    large_content = b'x' * (11 * 1024 * 1024)  # 11MB
    files = {
        'file': ('large.txt', io.BytesIO(large_content), 'text/plain')
    }
    data = {
        'title': '大文件测试'
    }
    
    response = await client.post(
        '/api/knowledge/upload',
        files=files,
        data=data
    )
    
    assert response.status_code == 400

@pytest.mark.asyncio
async def test_upload_missing_title(client: AsyncClient):
    """测试缺少必填字段"""
    file_content = b'Test content'
    files = {
        'file': ('test.txt', io.BytesIO(file_content), 'text/plain')
    }
    data = {
        'description': '缺少标题'
    }
    
    response = await client.post(
        '/api/knowledge/upload',
        files=files,
        data=data
    )
    
    assert response.status_code == 422