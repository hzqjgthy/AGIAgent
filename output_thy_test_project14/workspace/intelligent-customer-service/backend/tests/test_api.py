"""
后端API测试文件
测试所有核心端点的功能
"""
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
class TestAuthEndpoints:
    """认证相关测试"""
    
    async def test_register_user(self, async_client: AsyncClient):
        """测试用户注册"""
        response = await async_client.post(
            '/api/v1/auth/register',
            json={
                'username': 'testuser',
                'email': 'test@example.com',
                'password': 'testpass123',
                'full_name': 'Test User'
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert 'access_token' in data
        assert data['token_type'] == 'bearer'
    
    async def test_login(self, async_client: AsyncClient):
        """测试用户登录"""
        # 先注册
        await async_client.post(
            '/api/v1/auth/register',
            json={
                'username': 'loginuser',
                'email': 'login@example.com',
                'password': 'loginpass123',
                'full_name': 'Login User'
            }
        )
        
        # 再登录
        response = await async_client.post(
            '/api/v1/auth/login',
            json={
                'username': 'loginuser',
                'password': 'loginpass123'
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert 'access_token' in data
    
    async def test_get_current_user(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取当前用户信息"""
        response = await async_client.get(
            '/api/v1/auth/me',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert 'username' in data


@pytest.mark.asyncio
class TestDocumentEndpoints:
    """文档管理测试"""
    
    async def test_upload_document(self, async_client: AsyncClient, auth_headers: dict, test_file):
        """测试文档上传"""
        files = {'file': ('test.txt', test_file, 'text/plain')}
        response = await async_client.post(
            '/api/v1/documents/upload',
            headers=auth_headers,
            files=files
        )
        assert response.status_code == 200
        data = response.json()
        assert 'id' in data
        assert data['filename'] == 'test.txt'
    
    async def test_get_documents(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取文档列表"""
        response = await async_client.get(
            '/api/v1/documents',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert 'items' in data
    
    async def test_delete_document(self, async_client: AsyncClient, auth_headers: dict, test_file):
        """测试删除文档"""
        # 先上传
        files = {'file': ('delete_test.txt', test_file, 'text/plain')}
        upload_response = await async_client.post(
            '/api/v1/documents/upload',
            headers=auth_headers,
            files=files
        )
        doc_id = upload_response.json()['id']
        
        # 再删除
        response = await async_client.delete(
            f'/api/v1/documents/{doc_id}',
            headers=auth_headers
        )
        assert response.status_code == 200


@pytest.mark.asyncio
class TestChatEndpoints:
    """对话功能测试"""
    
    async def test_send_message(self, async_client: AsyncClient, auth_headers: dict):
        """测试发送消息"""
        response = await async_client.post(
            '/api/v1/chat/message',
            headers=auth_headers,
            json={
                'message': '你好，请介绍一下你的功能',
                'use_rag': True,
                'use_graph': True
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert 'answer' in data
        assert 'conversation_id' in data
    
    async def test_get_conversations(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取对话列表"""
        response = await async_client.get(
            '/api/v1/conversations',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert 'items' in data
    
    async def test_get_chat_history(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取对话历史"""
        # 先发送一条消息
        msg_response = await async_client.post(
            '/api/v1/chat/message',
            headers=auth_headers,
            json={'message': '测试消息'}
        )
        conversation_id = msg_response.json()['conversation_id']
        
        # 获取历史
        response = await async_client.get(
            f'/api/v1/chat/history?conversation_id={conversation_id}',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert 'items' in data


@pytest.mark.asyncio
class TestKnowledgeEndpoints:
    """知识图谱测试"""
    
    async def test_get_stats(self, async_client: AsyncClient, auth_headers: dict):
        """测试获取图谱统计"""
        response = await async_client.get(
            '/api/v1/knowledge/stats',
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert 'total_nodes' in data
        assert 'total_relationships' in data
    
    async def test_search_entities(self, async_client: AsyncClient, auth_headers: dict):
        """测试搜索实体"""
        response = await async_client.get(
            '/api/v1/knowledge/entities',
            headers=auth_headers,
            params={'keyword': 'test', 'limit': 10}
        )
        assert response.status_code == 200
        data = response.json()
        assert 'items' in data
    
    async def test_extract_entities(self, async_client: AsyncClient, auth_headers: dict):
        """测试从文本提取实体"""
        response = await async_client.post(
            '/api/v1/knowledge/extract',
            headers=auth_headers,
            json={'text': '苹果公司是一家科技公司，总部位于加利福尼亚。'}
        )
        assert response.status_code == 200
        data = response.json()
        assert 'entities' in data
        assert 'relationships' in data


# Fixtures
@pytest.fixture
async def async_client():
    """异步测试客户端"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        yield client


@pytest.fixture
async def auth_headers(async_client: AsyncClient):
    """获取认证头"""
    # 注册并登录测试用户
    await async_client.post(
        '/api/v1/auth/register',
        json={
            'username': 'fixtureuser',
            'email': 'fixture@example.com',
            'password': 'fixturepass123',
            'full_name': 'Fixture User'
        }
    )
    
    response = await async_client.post(
        '/api/v1/auth/login',
        json={
            'username': 'fixtureuser',
            'password': 'fixturepass123'
        }
    )
    
    token = response.json()['access_token']
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def test_file():
    """测试文件内容"""
    return b'This is a test document content for RAG processing.'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])