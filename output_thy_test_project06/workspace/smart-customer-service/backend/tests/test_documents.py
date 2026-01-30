import pytest
from unittest.mock import Mock, patch, MagicMock
from fastapi.testclient import TestClient
from io import BytesIO


def test_upload_document_success(client: TestClient, auth_headers: dict):
    """测试成功上传文档"""
    # Mock文件处理
    with patch('app.api.documents.document_service') as mock_doc_service:
        mock_doc_service.process_document.return_value = {
            'document_id': 1,
            'filename': 'test.txt',
            'status': 'processing'
        }
        
        # 创建模拟文件
        file_content = b'Test document content'
        files = {
            'file': ('test.txt', BytesIO(file_content), 'text/plain')
        }
        data = {
            'title': '测试文档',
            'description': '测试描述'
        }
        
        response = client.post('/api/documents/upload',
            headers=auth_headers,
            files=files,
            data=data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert 'document_id' in data
        assert data['filename'] == 'test.txt'


def test_upload_document_unauthorized(client: TestClient):
    """测试未授权上传文档"""
    file_content = b'Test content'
    files = {
        'file': ('test.txt', BytesIO(file_content), 'text/plain')
    }
    
    response = client.post('/api/documents/upload',
        files=files,
        data={'title': '测试'}
    )
    
    assert response.status_code == 401


def test_get_documents_list(client: TestClient, auth_headers: dict):
    """测试获取文档列表"""
    response = client.get('/api/documents', headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert 'documents' in data
    assert 'total' in data
    assert isinstance(data['documents'], list)


def test_get_document_detail(client: TestClient, auth_headers: dict):
    """测试获取文档详情"""
    # 先创建一个文档（通过Mock）
    with patch('app.api.documents.document_service') as mock_service:
        mock_service.get_document_by_id.return_value = MagicMock(
            id=1,
            title='测试文档',
            description='测试',
            filename='test.txt',
            status='ready',
            created_at='2024-01-01'
        )
        
        response = client.get('/api/documents/1', headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data['id'] == 1
        assert data['title'] == '测试文档'


def test_get_document_not_found(client: TestClient, auth_headers: dict):
    """测试获取不存在的文档"""
    with patch('app.api.documents.document_service') as mock_service:
        mock_service.get_document_by_id.return_value = None
        
        response = client.get('/api/documents/999', headers=auth_headers)
        assert response.status_code == 404


def test_delete_document(client: TestClient, auth_headers: dict):
    """测试删除文档"""
    with patch('app.api.documents.document_service') as mock_service:
        mock_service.get_document_by_id.return_value = MagicMock(id=1)
        mock_service.delete_document.return_value = True
        
        response = client.delete('/api/documents/1', headers=auth_headers)
        assert response.status_code == 200


def test_search_documents(client: TestClient, auth_headers: dict):
    """测试搜索文档"""
    response = client.get('/api/documents/search',
        headers=auth_headers,
        params={'query': '测试'}
    )
    assert response.status_code == 200
    data = response.json()
    assert 'results' in data


def test_document_stats(client: TestClient, auth_headers: dict):
    """测试获取文档统计信息"""
    response = client.get('/api/documents/stats', headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert 'total_documents' in data
    assert 'processing_documents' in data


def test_upload_pdf_document(client: TestClient, auth_headers: dict):
    """测试上传PDF文档"""
    with patch('app.api.documents.document_service') as mock_service:
        mock_service.process_document.return_value = {
            'document_id': 1,
            'filename': 'test.pdf',
            'status': 'processing'
        }
        
        # Mock PDF内容
        file_content = b'%PDF-1.4 test pdf content'
        files = {
            'file': ('test.pdf', BytesIO(file_content), 'application/pdf')
        }
        
        response = client.post('/api/documents/upload',
            headers=auth_headers,
            files=files,
            data={'title': 'PDF测试文档'}
        )
        
        assert response.status_code == 200


def test_document_validation(client: TestClient, auth_headers: dict):
    """测试文档验证"""
    # 测试空文件名
    file_content = b'Test'
    files = {
        'file': ('', BytesIO(file_content), 'text/plain')
    }
    
    response = client.post('/api/documents/upload',
        headers=auth_headers,
        files=files
    )
    
    # 应该返回验证错误
    assert response.status_code in [400, 422]


def test_get_document_chunks(client: TestClient, auth_headers: dict):
    """测试获取文档分块"""
    with patch('app.api.documents.document_service') as mock_service:
        mock_service.get_document_chunks.return_value = [
            {'id': 1, 'content': 'chunk 1'},
            {'id': 2, 'content': 'chunk 2'}
        ]
        
        response = client.get('/api/documents/1/chunks', headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)


def test_batch_delete_documents(client: TestClient, auth_headers: dict):
    """测试批量删除文档"""
    with patch('app.api.documents.document_service') as mock_service:
        mock_service.batch_delete_documents.return_value = {
            'deleted_count': 3
        }
        
        response = client.post('/api/documents/batch-delete',
            headers=auth_headers,
            json={'document_ids': [1, 2, 3]}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data['deleted_count'] == 3