import pytest
from fastapi.testclient import TestClient


def test_register_user(client: TestClient, test_user_data: dict):
    """测试用户注册"""
    response = client.post('/api/auth/register', json=test_user_data)
    assert response.status_code == 200
    data = response.json()
    assert data['username'] == test_user_data['username']
    assert data['email'] == test_user_data['email']
    assert 'id' in data
    assert 'password' not in data  # 确保密码不返回


def test_register_duplicate_user(client: TestClient, test_user_data: dict):
    """测试重复注册"""
    # 第一次注册
    client.post('/api/auth/register', json=test_user_data)
    
    # 第二次注册应该失败
    response = client.post('/api/auth/register', json=test_user_data)
    assert response.status_code == 400


def test_login_success(client: TestClient, test_user_data: dict):
    """测试成功登录"""
    # 先注册
    client.post('/api/auth/register', json=test_user_data)
    
    # 登录
    response = client.post('/api/auth/login', json={
        'username': test_user_data['username'],
        'password': test_user_data['password']
    })
    assert response.status_code == 200
    data = response.json()
    assert 'access_token' in data
    assert data['token_type'] == 'bearer'
    assert 'user' in data


def test_login_wrong_password(client: TestClient, test_user_data: dict):
    """测试错误密码登录"""
    client.post('/api/auth/register', json=test_user_data)
    
    response = client.post('/api/auth/login', json={
        'username': test_user_data['username'],
        'password': 'wrongpassword'
    })
    assert response.status_code == 401


def test_login_nonexistent_user(client: TestClient):
    """测试不存在的用户登录"""
    response = client.post('/api/auth/login', json={
        'username': 'nonexistent',
        'password': 'password'
    })
    assert response.status_code == 401


def test_get_current_user(client: TestClient, auth_headers: dict, test_user_data: dict):
    """测试获取当前用户信息"""
    response = client.get('/api/auth/me', headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data['username'] == test_user_data['username']
    assert data['email'] == test_user_data['email']


def test_get_current_user_unauthorized(client: TestClient):
    """测试未认证访问"""
    response = client.get('/api/auth/me')
    assert response.status_code == 401


def test_get_current_user_invalid_token(client: TestClient):
    """测试无效Token"""
    response = client.get('/api/auth/me', headers={
        'Authorization': 'Bearer invalid_token'
    })
    assert response.status_code == 401