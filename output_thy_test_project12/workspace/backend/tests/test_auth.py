import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.core.database import get_db, engine
from app.models.user import User
from app.models.conversation import Conversation
from app.models.knowledge_base import KnowledgeBase

client = TestClient(app)

@pytest.fixture(scope='function')
def db_session():
    '''创建测试数据库会话'''
    from app.core.database import Base
    Base.metadata.create_all(bind=engine)
    db = next(get_db()))
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)

def test_register_user(db_session: Session):
    '''测试用户注册'''
    response = client.post('/api/auth/register', json={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123'
    })
    assert response.status_code == 200
    data = response.json()
    assert data['username'] == 'testuser'
    assert data['email'] == 'test@example.com'
    assert 'id' in data

def test_login_user(db_session: Session):
    '''测试用户登录'''
    # 先注册用户
    user = User(
        username='testuser',
        email='test@example.com',
        hashed_password='$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzpLaEmc0a'
    )
    db_session.add(user)
    db_session.commit()
    
    # 测试登录
    response = client.post('/api/auth/login', data={
        'username': 'testuser',
        'password': 'password123'
    })
    assert response.status_code == 200
    data = response.json()
    assert 'access_token' in data
    assert data['token_type'] == 'bearer'

def test_get_current_user(db_session: Session):
    '''测试获取当前用户'''
    # 创建用户并登录
    user = User(
        username='testuser',
        email='test@example.com',
        hashed_password='$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzpLaEmc0a'
    )
    db_session.add(user)
    db_session.commit()
    
    login_response = client.post('/api/auth/login', data={
        'username': 'testuser',
        'password': 'password123'
    })
    token = login_response.json()['access_token']
    
    # 测试获取当前用户
    response = client.get('/api/auth/me', headers={
        'Authorization': f'Bearer {token}'
    })
    assert response.status_code == 200
    data = response.json()
    assert data['username'] == 'testuser'