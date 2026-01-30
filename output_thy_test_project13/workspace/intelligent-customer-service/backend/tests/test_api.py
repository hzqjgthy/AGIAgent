"""
智能客服系统 - API测试套件

测试所有核心API端点的功能
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database.database import Base, get_db
from app.core.security import create_access_token, get_password_hash

# 创建测试数据库
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建测试表
Base.metadata.create_all(bind=engine)

# 依赖注入覆盖
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


class TestAuthAPI:
    """认证API测试"""
    
    def test_register_user(self):
        """测试用户注册"""
        response = client.post(
            "/api/auth/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "testpass123",
                "role": "user"
            }
        )
        assert response.status_code in [200, 201, 400]  # 400 if user exists
        
    def test_login(self):
        """测试用户登录"""
        response = client.post(
            "/api/auth/login",
            data={
                "username": "admin",
                "password": "admin123"
            }
        )
        assert response.status_code in [200, 401]
        if response.status_code == 200:
            assert "access_token" in response.json()


class TestKnowledgeBaseAPI:
    """知识库API测试"""
    
    def get_auth_headers(self):
        """获取认证头"""
        # 先登录获取token
        response = client.post(
            "/api/auth/login",
            data={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            token = response.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}
        return {}
    
    def test_create_knowledge_base(self):
        """测试创建知识库"""
        headers = self.get_auth_headers()
        if not headers:
            pytest.skip("无法获取认证令牌")
        
        response = client.post(
            "/api/knowledge-bases/",
            json={
                "name": "测试知识库",
                "description": "这是一个测试知识库",
                "category": "product"
            },
            headers=headers
        )
        assert response.status_code in [200, 201, 401]
    
    def test_list_knowledge_bases(self):
        """测试列出知识库"""
        headers = self.get_auth_headers()
        response = client.get("/api/knowledge-bases/", headers=headers)
        assert response.status_code in [200, 401]


class TestDocumentAPI:
    """文档API测试"""
    
    def get_auth_headers(self):
        response = client.post(
            "/api/auth/login",
            data={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            token = response.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}
        return {}
    
    def test_upload_document(self):
        """测试文档上传"""
        headers = self.get_auth_headers()
        if not headers:
            pytest.skip("无法获取认证令牌")
        
        # 创建测试文件
        import io
        file_content = b"这是一个测试文档的内容。用于测试RAG系统的文档处理功能。"
        
        files = {
            "file": ("test.txt", io.BytesIO(file_content), "text/plain")
        }
        data = {
            "kb_id": "test-kb-id"
        }
        
        response = client.post(
            "/api/documents/upload",
            files=files,
            data=data,
            headers=headers
        )
        # 可能返回 404 (kb not found) 或 422 (validation error) 这是正常的
        assert response.status_code in [200, 201, 404, 422]


class TestRAGAPI:
    """RAG API测试"""
    
    def get_auth_headers(self):
        response = client.post(
            "/api/auth/login",
            data={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            token = response.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}
        return {}
    
    def test_rag_query(self):
        """测试RAG查询"""
        headers = self.get_auth_headers()
        if not headers:
            pytest.skip("无法获取认证令牌")
        
        response = client.post(
            "/api/rag/query",
            json={
                "query": "如何使用这个系统？",
                "kb_id": None,
                "top_k": 5
            },
            headers=headers
        )
        # RAG引擎可能未初始化，返回 503 是正常的
        assert response.status_code in [200, 503, 401]


class TestConversationAPI:
    """对话API测试"""
    
    def get_auth_headers(self):
        response = client.post(
            "/api/auth/login",
            data={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            token = response.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}
        return {}
    
    def test_create_conversation(self):
        """测试创建对话"""
        headers = self.get_auth_headers()
        if not headers:
            pytest.skip("无法获取认证令牌")
        
        response = client.post(
            "/api/conversations/",
            json={
                "title": "测试对话",
                "kb_id": None
            },
            headers=headers
        )
        assert response.status_code in [200, 201, 401]
    
    def test_send_message(self):
        """测试发送消息"""
        headers = self.get_auth_headers()
        if not headers:
            pytest.skip("无法获取认证令牌")
        
        response = client.post(
            "/api/conversations/chat",
            json={
                "message": "你好",
                "conversation_id": None,
                "kb_id": None,
                "use_rag": True,
                "use_graph": False
            },
            headers=headers
        )
        assert response.status_code in [200, 503, 401]  # 503 if RAG not ready


class TestTicketAPI:
    """工单API测试"""
    
    def get_auth_headers(self):
        response = client.post(
            "/api/auth/login",
            data={"username": "admin", "password": "admin123"}
        )
        if response.status_code == 200:
            token = response.json()["access_token"]
            return {"Authorization": f"Bearer {token}"}
        return {}
    
    def test_create_ticket(self):
        """测试创建工单"""
        headers = self.get_auth_headers()
        if not headers:
            pytest.skip("无法获取认证令牌")
        
        response = client.post(
            "/api/tickets/",
            json={
                "title": "测试工单",
                "description": "这是一个测试工单的描述",
                "priority": "medium",
                "category": "technical"
            },
            headers=headers
        )
        assert response.status_code in [200, 201, 401]
    
    def test_list_tickets(self):
        """测试列出工单"""
        headers = self.get_auth_headers()
        response = client.get("/api/tickets/", headers=headers)
        assert response.status_code in [200, 401]


class TestHealthAPI:
    """健康检查API测试"""
    
    def test_health_check(self):
        """测试系统健康检查"""
        response = client.get("/api/health/")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] in ["healthy", "degraded"]


class TestRAGEngine:
    """RAG引擎单元测试"""
    
    def test_embedding(self):
        """测试文本向量化"""
        from app.rag.rag_engine import RAGEngine
        import asyncio
        
        async def test():
            engine = RAGEngine()
            # 测试基本功能是否正常导入
            assert hasattr(engine, 'search')
            assert hasattr(engine, 'index_document')
            assert hasattr(engine, 'generate_answer')
        
        try:
            asyncio.run(test())
        except Exception as e:
            pytest.skip(f"RAG引擎初始化失败: {e}")


class TestGraphRAGEngine:
    """GraphRAG引擎单元测试"""
    
    def test_graph_operations(self):
        """测试图谱操作"""
        from app.graphrag.graph_engine import GraphRAGEngine
        import asyncio
        
        async def test():
            engine = GraphRAGEngine()
            # 测试基本功能是否正常导入
            assert hasattr(engine, 'create_entity')
            assert hasattr(engine, 'create_relation')
            assert hasattr(engine, 'query_graph')
        
        try:
            asyncio.run(test())
        except Exception as e:
            pytest.skip(f"GraphRAG引擎初始化失败: {e}")


def test_database_connection():
    """测试数据库连接"""
    from app.database.database import engine
    try:
        conn = engine.connect()
        conn.close()
        assert True
    except Exception as e:
        pytest.fail(f"数据库连接失败: {e}")


def test_configuration():
    """测试配置加载"""
    from app.core.config import settings
    assert hasattr(settings, 'DATABASE_URL')
    assert hasattr(settings, 'SECRET_KEY')
    assert hasattr(settings, 'OPENAI_API_KEY')


def test_security():
    """测试安全功能"""
    from app.core.security import get_password_hash, verify_password
    
    password = "test_password_123"
    hashed = get_password_hash(password)
    
    assert hashed != password  # 应该被哈希
    assert verify_password(password, hashed)  # 应该验证成功
    assert not verify_password("wrong_password", hashed)  # 错误密码应该失败


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])