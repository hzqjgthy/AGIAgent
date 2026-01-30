"""
API测试模块
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import get_db, Base
from app.models.database import User, Conversation, Message, Document
from app.utils.auth import get_password_hash

# 测试数据库配置
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


# 重写数据库依赖
app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture
def db():
    """创建测试数据库会话"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_user(db):
    """创建测试用户"""
    user = User(
        username="testuser",
        hashed_password=get_password_hash("testpass123")
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture
def auth_headers(test_user):
    """获取认证头"""
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "testuser", "password": "testpass123"}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


class TestAuthAPI:
    """认证API测试"""
    
    def test_register_user(self):
        """测试用户注册"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "username": "newuser",
                "password": "newpass123",
                "email": "newuser@example.com"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "newuser"
        assert "id" in data
    
    def test_login_user(self, test_user):
        """测试用户登录"""
        response = client.post(
            "/api/v1/auth/login",
            data={"username": "testuser", "password": "testpass123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_invalid_user(self):
        """测试无效用户登录"""
        response = client.post(
            "/api/v1/auth/login",
            data={"username": "invalid", "password": "wrongpass"}
        )
        assert response.status_code == 401


class TestChatAPI:
    """聊天API测试"""
    
    def test_create_conversation(self, db, auth_headers):
        """测试创建会话"""
        response = client.post(
            "/api/v1/chat/conversations",
            json={"title": "测试会话"},
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "测试会话"
        assert "id" in data
    
    def test_send_message(self, db, test_user, auth_headers):
        """测试发送消息"""
        # 先创建会话
        conversation = Conversation(
            user_id=test_user.id,
            title="测试会话"
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        
        # 发送消息
        response = client.post(
            "/api/v1/chat/chat",
            json={
                "message": "你好，请问有什么可以帮助您的？",
                "conversation_id": conversation.id,
                "use_rag": False
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "conversation_id" in data
    
    def test_get_conversations(self, auth_headers):
        """测试获取会话列表"""
        response = client.get(
            "/api/v1/chat/conversations",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestDocumentAPI:
    """文档API测试"""
    
    def test_upload_document(self, auth_headers):
        """测试文档上传"""
        # 创建一个临时文本文件
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("这是一个测试文档内容")
            temp_path = f.name
        
        try:
            with open(temp_path, "rb") as f:
                response = client.post(
                    "/api/v1/documents/upload",
                    files={"file": ("test.txt", f, "text/plain")},
                    headers=auth_headers
                )
            assert response.status_code == 200
            data = response.json()
            assert data["filename"] == "test.txt"
            assert data["status"] in ["processing", "uploaded"]
        finally:
            os.unlink(temp_path)
    
    def test_get_documents(self, auth_headers):
        """测试获取文档列表"""
        response = client.get(
            "/api/v1/documents",
            headers=auth_headers
        )
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestRAGServices:
    """RAG服务测试"""
    
    def test_vector_rag_search(self):
        """测试向量检索"""
        from app.services.rag.vector_rag import VectorRAGService
        
        service = VectorRAGService()
        # 这个测试需要实际运行Qdrant，在实际测试中可能会被跳过
        # 这里仅作为示例
        assert service is not None
    
    def test_hybrid_rag_search(self):
        """测试混合检索"""
        from app.services.rag.hybrid_rag import HybridRAGService
        
        service = HybridRAGService()
        assert service is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])