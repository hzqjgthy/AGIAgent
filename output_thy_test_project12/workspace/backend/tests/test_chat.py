import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.core.database import get_db, engine
from app.models.user import User
from app.models.conversation import Conversation, Message
from app.models.knowledge_base import KnowledgeBase

client = TestClient(app)

@pytest.fixture(scope='function')
def db_session():
    '''创建测试数据库会话'''
    from app.core.database import Base
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope='function')
def auth_token(db_session: Session):
    '''创建测试用户并返回token'''
    # 创建用户
    user = User(
        username='testuser',
        email='test@example.com',
        hashed_password='$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzpLaEmc0a'
    )
    db_session.add(user)
    db_session.commit()
    
    # 登录获取token
    response = client.post('/api/auth/login', data={
        'username': 'testuser',
        'password': 'password123'
    })
    return response.json()['access_token']

def test_create_conversation(db_session: Session, auth_token: str):
    '''测试创建对话'''
    response = client.post('/api/chat/conversations', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    assert response.status_code == 200
    data = response.json()
    assert 'conversation_id' in data
    assert 'session_id' in data
    assert data['title'] == '新对话'

def test_get_conversations(db_session: Session, auth_token: str):
    '''测试获取对话列表'''
    # 先创建对话
    client.post('/api/chat/conversations', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    
    # 获取对话列表
    response = client.get('/api/chat/conversations', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    assert response.status_code == 200
    data = response.json()
    assert 'conversations' in data
    assert len(data['conversations']) >= 1

def test_send_message(db_session: Session, auth_token: str):
    '''测试发送消息'''
    # 创建对话
    conv_response = client.post('/api/chat/conversations', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    conversation_id = conv_response.json()['conversation_id']
    
    # 发送消息
    response = client.post(f'/api/chat/conversations/{conversation_id}/message', 
        json={
            'message': '你好，请问有什么可以帮助您的？',
            'use_rag': False
        },
        headers={
            'Authorization': f'Bearer {auth_token}'
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert 'response' in data
    assert 'message_id' in data
    assert data['role'] == 'assistant'

def test_delete_conversation(db_session: Session, auth_token: str):
    '''测试删除对话'''
    # 创建对话
    conv_response = client.post('/api/chat/conversations', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    conversation_id = conv_response.json()['conversation_id']
    
    # 删除对话
    response = client.delete(f'/api/chat/conversations/{conversation_id}', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    assert response.status_code == 200
    assert 'message' in response.json()

def test_submit_feedback(db_session: Session, auth_token: str):
    '''测试提交反馈'''
    # 创建对话
    conv_response = client.post('/api/chat/conversations', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    conversation_id = conv_response.json()['conversation_id']
    
    # 发送消息
    msg_response = client.post(f'/api/chat/conversations/{conversation_id}/message',
        json={
            'message': '测试消息',
            'use_rag': False
        },
        headers={
            'Authorization': f'Bearer {auth_token}'
        }
    )
    message_id = msg_response.json()['message_id']
    
    # 提交反馈
    response = client.post(f'/api/chat/conversations/{conversation_id}/feedback',
        json={
            'message_id': message_id,
            'rating': 1,
            'comment': '很有帮助'
        },
        headers={
            'Authorization': f'Bearer {auth_token}'
        }
    )
    assert response.status_code == 200