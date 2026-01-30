"""
API接口测试
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.models.database import Base, get_db
from app.core.config import settings

# 测试数据库
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()

def test_root(client):
    """测试根路径"""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert data["message"] == "欢迎使用智能客服系统"

def test_health_check(client):
    """测试健康检查"""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"

def test_chat_api(client):
    """测试聊天API"""
    response = client.post(
        "/api/v1/chat/stream",
        json={
            "query": "你好",
            "conversation_id": None,
            "use_rag": True,
            "use_graph": True
        }
    )
    # 注意：流式响应需要特殊处理
    # 这里主要测试API是否可访问
    assert response.status_code == 200

def test_get_analytics(client):
    """测试获取统计数据"""
    response = client.get("/api/v1/chat/analytics")
    assert response.status_code == 200
    data = response.json()
    assert "total_queries" in data
    assert "success_rate" in data