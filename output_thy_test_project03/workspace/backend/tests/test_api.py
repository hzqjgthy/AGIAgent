"""
API路由测试
测试所有API端点的功能
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database.connection import Base, get_db
from app.core.config import settings

# 测试数据库配置
SQLALCHEMY_DATABASE_URL = 'sqlite:///./test.db'
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={'check_same_thread': False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope='module')
def client():
    """创建测试客户端"""
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)

class TestHealthAPI:
    """健康检查API测试"""
    
    def test_health_check(self, client):
        """测试健康检查端点"""
        response = client.get('/health')
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert 'version' in data
        assert 'timestamp' in data

class TestChatAPI:
    """聊天API测试"""
    
    def test_send_message(self, client):
        """测试发送消息"""
        response = client.post(
            '/api/chat/completions',
            json={
                'message': '你好，我想了解产品信息',
                'use_graphrag': False
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert 'response' in data
        assert 'approach' in data
        
    def test_send_message_with_graphrag(self, client):
        """测试使用GraphRAG发送消息"""
        response = client.post(
            '/api/chat/completions',
            json={
                'message': '用户之间的合作关系是什么？',
                'use_graphrag': True
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert 'response' in data
        assert data.get('approach') == 'graphrag'
        
    def test_get_conversations(self, client):
        """测试获取对话列表"""
        response = client.get('/api/chat/conversations')
        assert response.status_code == 200
        assert isinstance(response.json(), list)

class TestKnowledgeAPI:
    """知识库API测试"""
    
    def test_get_stats(self, client):
        """测试获取统计信息"""
        response = client.get('/api/knowledge/stats')
        assert response.status_code == 200
        data = response.json()
        assert 'vector_database' in data
        assert 'graph_database' in data
        
    def test_add_document(self, client):
        """测试添加文档"""
        response = client.post(
            '/api/knowledge/documents',
            json={
                'id': 'test_doc_001',
                'title': '测试文档',
                'content': '这是一个测试文档的内容',
                'metadata': {'source': 'test'}
            }
        )
        assert response.status_code == 200 or response.status_code == 201
        
    def test_search_documents(self, client):
        """测试搜索文档"""
        response = client.post(
            '/api/knowledge/search',
            json={'query': '测试'}
        )
        assert response.status_code == 200
        data = response.json()
        assert 'results' in data
        
    def test_clear_knowledge_base(self, client):
        """测试清空知识库"""
        response = client.delete('/api/knowledge/clear')
        assert response.status_code == 200

class TestAdminAPI:
    """管理员API测试"""
    
    def test_get_stats(self, client):
        """测试获取系统统计"""
        response = client.get('/api/admin/stats')
        assert response.status_code == 200
        data = response.json()
        assert 'total_users' in data
        
    def test_get_users(self, client):
        """测试获取用户列表"""
        response = client.get('/api/admin/users')
        assert response.status_code == 200
        assert isinstance(response.json(), list)
        
    def test_add_user(self, client):
        """测试添加用户"""
        response = client.post(
            '/api/admin/users',
            json={
                'username': 'test_user',
                'email': 'test@example.com',
                'password': 'password123',
                'role': 'user'
            }
        )
        assert response.status_code == 200 or response.status_code == 201

@pytest.mark.asyncio
class TestWebSocketAPI:
    """WebSocket API测试"""
    
    async def test_websocket_connection(self, client):
        """测试WebSocket连接"""
        # 注意：TestClient 不完全支持 WebSocket 测试
        # 这里仅作为示例结构
        pass