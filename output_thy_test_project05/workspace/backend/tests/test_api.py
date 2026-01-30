import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_read_root():
    """测试根路径"""
    response = client.get('/')
    assert response.status_code == 200
    data = response.json()
    assert 'message' in data
    assert 'version' in data

def test_health_check():
    """测试健康检查"""
    response = client.get('/health')
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'healthy'

def test_login():
    """测试登录"""
    response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'admin123'}
    )
    assert response.status_code == 200
    data = response.json()
    assert 'access_token' in data
    assert data['token_type'] == 'bearer'

def test_login_invalid_credentials():
    """测试无效登录"""
    response = client.post(
        '/api/auth/login',
        json={'username': 'invalid', 'password': 'wrong'}
    )
    assert response.status_code == 401

def test_chat_message_without_auth():
    """测试未授权聊天"""
    response = client.post(
        '/api/chat/message',
        json={'message': 'Hello'}
    )
    assert response.status_code == 401

def test_chat_message_with_auth():
    """测试授权聊天"""
    # 先登录获取token
    login_response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'admin123'}
    )
    token = login_response.json()['access_token']
    
    # 发送消息
    response = client.post(
        '/api/chat/message',
        json={'message': '你好'},
        headers={'Authorization': f'Bearer {token}'}
    )
    assert response.status_code == 200
    data = response.json()
    assert 'answer' in data

def test_similar_search():
    """测试相似度搜索"""
    login_response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'admin123'}
    )
    token = login_response.json()['access_token']
    
    response = client.post(
        '/api/chat/search',
        json={'query': 'test', 'top_k': 3},
        headers={'Authorization': f'Bearer {token}'}
    )
    assert response.status_code == 200
    data = response.json()
    assert 'results' in data

def test_get_documents():
    """测试获取文档列表"""
    login_response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'admin123'}
    )
    token = login_response.json()['access_token']
    
    response = client.get(
        '/api/documents/list',
        headers={'Authorization': f'Bearer {token}'}
    )
    assert response.status_code == 200
    data = response.json()
    assert 'documents' in data

def test_get_graph_stats():
    """测试获取图谱统计"""
    login_response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'admin123'}
    )
    token = login_response.json()['access_token']
    
    response = client.get(
        '/api/knowledge-graph/stats',
        headers={'Authorization': f'Bearer {token}'}
    )
    assert response.status_code == 200
    data = response.json()
    assert 'entity_count' in data

def test_get_analytics():
    """测试获取分析数据"""
    login_response = client.post(
        '/api/auth/login',
        json={'username': 'admin', 'password': 'admin123'}
    )
    token = login_response.json()['access_token']
    
    response = client.get(
        '/api/analytics/dashboard',
        headers={'Authorization': f'Bearer {token}'}
    )
    assert response.status_code == 200
    data = response.json()
    assert 'total_conversations' in data

def test_register():
    """测试注册"""
    response = client.post(
        '/api/auth/register',
        json={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpass123'
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data['message'] == 'User registered successfully'