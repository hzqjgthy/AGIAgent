import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import app
from app.database import get_db
from app.models.user import User
from app.core.security import get_password_hash


@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def test_user():
    """创建测试用户"""
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123"
    }


class TestAuthAPI:
    """认证API测试"""
    
    async def test_register(self, client: AsyncClient, test_user):
        """测试用户注册"""
        response = await client.post("/api/auth/register", json=test_user)
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == test_user["username"]
        assert data["email"] == test_user["email"]
        assert "id" in data

    async def test_login(self, client: AsyncClient, test_user):
        """测试用户登录"""
        # 先注册用户
        await client.post("/api/auth/register", json=test_user)
        
        # 登录
        login_data = {
            "username": test_user["username"],
            "password": test_user["password"]
        }
        response = await client.post("/api/auth/login", data=login_data)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    async def test_login_wrong_password(self, client: AsyncClient, test_user):
        """测试错误密码登录"""
        await client.post("/api/auth/register", json=test_user)
        
        login_data = {
            "username": test_user["username"],
            "password": "wrongpassword"
        }
        response = await client.post("/api/auth/login", data=login_data)
        assert response.status_code == 401


class TestKnowledgeBaseAPI:
    """知识库API测试"""
    
    async def test_create_knowledge_base(self, client: AsyncClient):
        """测试创建知识库"""
        # 首先登录获取token
        user = {
            "username": "kb_test_user",
            "email": "kb@example.com",
            "password": "testpass123"
        }
        await client.post("/api/auth/register", json=user)
        
        login_response = await client.post("/api/auth/login", data={
            "username": user["username"],
            "password": user["password"]
        })
        token = login_response.json()["access_token"]
        
        headers = {"Authorization": f"Bearer {token}"}
        kb_data = {
            "name": "测试知识库",
            "description": "这是一个测试知识库"
        }
        
        response = await client.post("/api/knowledge-bases/", json=kb_data, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == kb_data["name"]
        assert data["description"] == kb_data["description"]

    async def test_list_knowledge_bases(self, client: AsyncClient):
        """测试列出知识库"""
        # 登录
        user = {
            "username": "list_user",
            "email": "list@example.com",
            "password": "testpass123"
        }
        await client.post("/api/auth/register", json=user)
        login_response = await client.post("/api/auth/login", data={
            "username": user["username"],
            "password": user["password"]
        })
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 创建知识库
        kb_data = {"name": "测试KB"}
        await client.post("/api/knowledge-bases/", json=kb_data, headers=headers)
        
        # 列出知识库
        response = await client.get("/api/knowledge-bases/", headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1


class TestChatAPI:
    """聊天API测试"""
    
    async def test_send_message(self, client: AsyncClient):
        """测试发送消息"""
        # 登录
        user = {
            "username": "chat_user",
            "email": "chat@example.com",
            "password": "testpass123"
        }
        await client.post("/api/auth/register", json=user)
        login_response = await client.post("/api/auth/login", data={
            "username": user["username"],
            "password": user["password"]
        })
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 发送消息
        message_data = {
            "message": "你好",
            "stream": False
        }
        response = await client.post("/api/chat/message", json=message_data, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert "content" in data
        assert "message_id" in data


class TestDocumentAPI:
    """文档API测试"""
    
    async def test_upload_document(self, client: AsyncClient):
        """测试文档上传"""
        # 登录
        user = {
            "username": "doc_user",
            "email": "doc@example.com",
            "password": "testpass123"
        }
        await client.post("/api/auth/register", json=user)
        login_response = await client.post("/api/auth/login", data={
            "username": user["username"],
            "password": user["password"]
        })
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 创建知识库
        kb_data = {"name": "文档测试KB"}
        kb_response = await client.post("/api/knowledge-bases/", json=kb_data, headers=headers)
        kb_id = kb_response.json()["id"]
        
        # 创建测试文件
        files = {"file": ("test.txt", "这是测试文档内容", "text/plain")}
        
        response = await client.post(
            f"/api/knowledge-bases/{kb_id}/documents",
            headers=headers,
            files=files
        )
        assert response.status_code == 200
        data = response.json()
        assert "filename" in data
        assert data["filename"] == "test.txt"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])