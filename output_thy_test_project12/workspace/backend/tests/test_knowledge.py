import pytest
import os
import tempfile
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.core.database import get_db, engine
from app.models.user import User
from app.models.knowledge_base import KnowledgeBase, Document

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
    user = User(
        username='testuser',
        email='test@example.com',
        hashed_password='$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzpLaEmc0a'
    )
    db_session.add(user)
    db_session.commit()
    
    response = client.post('/api/auth/login', data={
        'username': 'testuser',
        'password': 'password123'
    })
    return response.json()['access_token']

def test_create_knowledge_base(db_session: Session, auth_token: str):
    '''测试创建知识库'''
    response = client.post('/api/knowledge/bases',
        json={
            'name': '测试知识库',
            'description': '这是一个测试知识库',
            'chunk_size': 1000,
            'chunk_overlap': 200,
            'enable_graph': True
        },
        headers={
            'Authorization': f'Bearer {auth_token}'
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data['name'] == '测试知识库'
    assert data['enable_graph'] is True
    assert 'id' in data

def test_get_knowledge_bases(db_session: Session, auth_token: str):
    '''测试获取知识库列表'''
    # 先创建知识库
    client.post('/api/knowledge/bases',
        json={
            'name': '测试知识库',
            'description': '测试描述',
            'chunk_size': 500,
            'chunk_overlap': 100,
            'enable_graph': False
        },
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    
    # 获取列表
    response = client.get('/api/knowledge/bases', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    assert response.status_code == 200
    data = response.json()
    assert 'knowledge_bases' in data
    assert len(data['knowledge_bases']) >= 1

def test_delete_knowledge_base(db_session: Session, auth_token: str):
    '''测试删除知识库'''
    # 创建知识库
    create_response = client.post('/api/knowledge/bases',
        json={
            'name': '待删除知识库',
            'description': '测试删除',
            'chunk_size': 500,
            'chunk_overlap': 100,
            'enable_graph': False
        },
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    kb_id = create_response.json()['id']
    
    # 删除知识库
    response = client.delete(f'/api/knowledge/bases/{kb_id}', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    assert response.status_code == 200

def test_upload_document(db_session: Session, auth_token: str):
    '''测试上传文档'''
    # 创建知识库
    kb_response = client.post('/api/knowledge/bases',
        json={
            'name': '文档测试知识库',
            'description': '测试文档上传',
            'chunk_size': 500,
            'chunk_overlap': 100,
            'enable_graph': False
        },
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    kb_id = kb_response.json()['id']
    
    # 创建测试文件
    test_content = '这是一个测试文档。包含了一些简单的文本内容。用于测试文档上传和处理功能。'
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        test_file_path = f.name
    
    try:
        # 上传文档
        with open(test_file_path, 'rb') as f:
            files = {'file': ('test.txt', f, 'text/plain')}
            response = client.post(
                f'/api/knowledge/bases/{kb_id}/upload',
                files=files,
                headers={'Authorization': f'Bearer {auth_token}'}
            )
        assert response.status_code == 200
        data = response.json()
        assert 'document_id' in data
    finally:
        # 清理临时文件
        if os.path.exists(test_file_path):
            os.unlink(test_file_path)

def test_get_documents(db_session: Session, auth_token: str):
    '''测试获取文档列表'''
    # 创建知识库
    kb_response = client.post('/api/knowledge/bases',
        json={
            'name': '文档列表测试',
            'description': '测试',
            'chunk_size': 500,
            'chunk_overlap': 100,
            'enable_graph': False
        },
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    kb_id = kb_response.json()['id']
    
    # 获取文档列表
    response = client.get(f'/api/knowledge/bases/{kb_id}/documents', headers={
        'Authorization': f'Bearer {auth_token}'
    })
    assert response.status_code == 200
    data = response.json()
    assert 'documents' in data

def test_search_knowledge(db_session: Session, auth_token: str):
    '''测试知识搜索'''
    # 创建知识库
    kb_response = client.post('/api/knowledge/bases',
        json={
            'name': '搜索测试知识库',
            'description': '测试搜索',
            'chunk_size': 500,
            'chunk_overlap': 100,
            'enable_graph': False
        },
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    kb_id = kb_response.json()['id']
    
    # 执行搜索
    response = client.post(f'/api/knowledge/bases/{kb_id}/search',
        json={
            'query': '测试查询',
            'top_k': 5
        },
        headers={'Authorization': f'Bearer {auth_token}'}
    )
    assert response.status_code == 200
    data = response.json()
    assert 'vector_results' in data