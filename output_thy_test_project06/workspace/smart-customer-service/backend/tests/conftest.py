import pytest
import asyncio
from typing import Generator, AsyncGenerator
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.database import Base, get_db
from app.core.config import settings

# 使用内存SQLite数据库进行测试
SQLITE_DATABASE_URL = 'sqlite:///:memory:'

engine = create_engine(
    SQLITE_DATABASE_URL,
    connect_args={'check_same_thread': False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope='function')
def db() -> Generator[Session, None, None]:
    """创建测试数据库会话"""
    Base.metadata.create_all(bind=engine)
    db_session = TestingSessionLocal()
    try:
        yield db_session
    finally:
        db_session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope='function')
def client(db: Session) -> Generator[TestClient, None, None]:
    """创建测试客户端"""
    def override_get_db():
        try:
            yield db
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def test_user_data():
    """测试用户数据"""
    return {
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'testpass123'
    }


@pytest.fixture
def auth_headers(client: TestClient, test_user_data: dict):
    """获取认证头"""
    # 注册用户
    client.post('/api/auth/register', json=test_user_data)
    
    # 登录获取token
    response = client.post('/api/auth/login', json={
        'username': test_user_data['username'],
        'password': test_user_data['password']
    })
    
    token = response.json()['access_token']
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def sample_document():
    """示例文档数据"""
    return {
        'title': '测试文档',
        'description': '这是一个测试文档',
        'content': '智能客服系统是一个基于RAG和GraphRAG技术的问答系统。它可以处理多种文档格式，提供准确的答案。'
    }


@pytest.fixture
def mock_llm_response():
    """模拟LLM响应"""
    return {
        'response': '这是一个测试回答',
        'model': 'llama3',
        'done': True
    }


@pytest.fixture
def mock_vector_search():
    """模拟向量搜索结果"""
    return [
        {
            'content': '智能客服系统使用RAG技术',
            'metadata': {'source': 'test.txt', 'page': 1},
            'score': 0.95
        },
        {
            'content': 'GraphRAG结合了知识图谱',
            'metadata': {'source': 'test.txt', 'page': 2},
            'score': 0.88
        }
    ]


@pytest.fixture
def mock_graph_data():
    """模拟图谱数据"""
    return {
        'entities': [
            {'name': '智能客服', 'type': 'Technology'},
            {'name': 'RAG', 'type': 'Technology'}
        ],
        'relationships': [
            {'source': '智能客服', 'target': 'RAG', 'type': 'USES'}
        ]
    }


@pytest.fixture(scope='session')
def event_loop():
    """创建事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()