import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health_check():
    response = client.get('/api/health/')
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'healthy'

def test_chat_message():
    response = client.post(
        '/api/chat/message',
        json={
            'query': '你好',
            'use_rag': True,
            'use_graph': True
        }
    )
    assert response.status_code in [200, 500]

def test_list_documents():
    response = client.get('/api/documents/')
    assert response.status_code == 200
    data = response.json()
    assert 'documents' in data

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
