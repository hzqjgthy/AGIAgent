"""
API测试模块
测试FastAPI的所有端点
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def mock_auth():
    """模拟认证"""
    with patch('app.api.v1.auth.verify_token') as mock:
        mock.return_value = {"sub": "test_user", "user_id": 1}
        yield mock


class TestHealthEndpoint:
    """健康检查端点测试"""
    
    def test_health_check(self, client):
        """测试健康检查"""
        response = client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"


class TestChatEndpoints:
    """聊天相关端点测试"""
    
    def test_create_conversation(self, client, mock_auth):
        """测试创建对话"""
        with patch('app.api.v1.chat.create_conversation') as mock_create:
            mock_create.return_value = {
                "id": 1,
                "title": "新对话",
                "user_id": 1
            }
            
            response = client.post(
                "/api/v1/conversations",
                json={"title": "新对话"},
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["title"] == "新对话"
    
    def test_get_conversations(self, client, mock_auth):
        """测试获取对话列表"""
        with patch('app.api.v1.chat.get_conversations') as mock_get:
            mock_get.return_value = [
                {"id": 1, "title": "对话1"},
                {"id": 2, "title": "对话2"}
            ]
            
            response = client.get(
                "/api/v1/conversations",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 2
    
    def test_send_message(self, client, mock_auth):
        """测试发送消息"""
        with patch('app.api.v1.chat.process_message') as mock_process:
            mock_process.return_value = {
                "answer": "这是测试答案",
                "sources": ["doc1", "doc2"]
            }
            
            response = client.post(
                "/api/v1/conversations/1/messages",
                json={"content": "测试问题"},
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "answer" in data


class TestKnowledgeBaseEndpoints:
    """知识库相关端点测试"""
    
    def test_upload_document(self, client, mock_auth):
        """测试上传文档"""
        with patch('app.api.v1.knowledge.process_document') as mock_process:
            mock_process.return_value = {
                "status": "success",
                "chunks": 10,
                "entities": 5
            }
            
            # 创建模拟文件
            file_content = b"Test document content"
            
            response = client.post(
                "/api/v1/knowledge/upload",
                files={"file": ("test.txt", file_content, "text/plain")},
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
    
    def test_get_documents(self, client, mock_auth):
        """测试获取文档列表"""
        with patch('app.api.v1.knowledge.get_documents') as mock_get:
            mock_get.return_value = [
                {"id": 1, "filename": "doc1.txt", "status": "processed"},
                {"id": 2, "filename": "doc2.txt", "status": "processing"}
            ]
            
            response = client.get(
                "/api/v1/knowledge/documents",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) >= 0
    
    def test_delete_document(self, client, mock_auth):
        """测试删除文档"""
        with patch('app.api.v1.knowledge.delete_document') as mock_delete:
            mock_delete.return_value = {"status": "success"}
            
            response = client.delete(
                "/api/v1/knowledge/documents/1",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
    
    def test_search_knowledge(self, client, mock_auth):
        """测试搜索知识库"""
        with patch('app.api.v1.knowledge.search_knowledge') as mock_search:
            mock_search.return_value = [
                {
                    "content": "相关内容",
                    "metadata": {"source": "test.txt"},
                    "score": 0.85
                }
            ]
            
            response = client.get(
                "/api/v1/knowledge/search?query=测试",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) > 0


class TestGraphEndpoints:
    """知识图谱相关端点测试"""
    
    def test_get_graph_stats(self, client, mock_auth):
        """测试获取图谱统计"""
        with patch('app.api.v1.graph.get_statistics') as mock_stats:
            mock_stats.return_value = {
                "total_nodes": 100,
                "total_relationships": 150,
                "node_types": {"概念": 50, "实体": 50}
            }
            
            response = client.get(
                "/api/v1/graph/stats",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "total_nodes" in data
    
    def test_search_entity(self, client, mock_auth):
        """测试搜索实体"""
        with patch('app.api.v1.graph.search_entities') as mock_search:
            mock_search.return_value = [
                {"name": "智能客服", "type": "系统"},
                {"name": "RAG", "type": "技术"}
            ]
            
            response = client.get(
                "/api/v1/graph/search?entity=智能",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) > 0
    
    def test_get_subgraph(self, client, mock_auth):
        """测试获取子图"""
        with patch('app.api.v1.graph.get_subgraph') as mock_subgraph:
            mock_subgraph.return_value = {
                "nodes": [
                    {"id": "1", "name": "中心实体", "type": "概念"}
                ],
                "relationships": [
                    {"from": "1", "to": "2", "type": "LINKS_TO"}
                ]
            }
            
            response = client.get(
                "/api/v1/graph/subgraph?entity=中心实体&radius=2",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "nodes" in data
            assert "relationships" in data


class TestDashboardEndpoints:
    """数据看板相关端点测试"""
    
    def test_get_dashboard_stats(self, client, mock_auth):
        """测试获取看板统计"""
        with patch('app.api.v1.dashboard.get_statistics') as mock_stats:
            mock_stats.return_value = {
                "total_conversations": 1234,
                "total_documents": 56,
                "total_nodes": 789,
                "active_users": 45
            }
            
            response = client.get(
                "/api/v1/dashboard/stats",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "total_conversations" in data
    
    def test_get_recent_activity(self, client, mock_auth):
        """测试获取最近活动"""
        with patch('app.api.v1.dashboard.get_recent_activity') as mock_activity:
            mock_activity.return_value = [
                {
                    "type": "upload",
                    "description": "上传了新文档",
                    "timestamp": "2024-01-01T12:00:00"
                },
                {
                    "type": "chat",
                    "description": "创建了新对话",
                    "timestamp": "2024-01-01T11:30:00"
                }
            ]
            
            response = client.get(
                "/api/v1/dashboard/activity?limit=10",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert len(data) > 0
    
    def test_get_system_status(self, client, mock_auth):
        """测试获取系统状态"""
        with patch('app.api.v1.dashboard.get_system_status') as mock_status:
            mock_status.return_value = {
                "rag_service": "healthy",
                "graph_service": "healthy",
                "database": "healthy"
            }
            
            response = client.get(
                "/api/v1/dashboard/system-status",
                headers={"Authorization": "Bearer test_token"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "rag_service" in data


class TestAuthentication:
    """认证测试"""
    
    def test_login(self, client):
        """测试登录"""
        with patch('app.api.v1.auth.authenticate_user') as mock_auth:
            mock_auth.return_value = {
                "access_token": "test_token",
                "token_type": "bearer",
                "user": {"id": 1, "username": "test"}
            }
            
            response = client.post(
                "/api/v1/auth/login",
                data={"username": "test", "password": "test"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert "access_token" in data
    
    def test_invalid_token(self, client):
        """测试无效token"""
        with patch('app.api.v1.auth.verify_token') as mock_verify:
            mock_verify.return_value = None
            
            response = client.get(
                "/api/v1/conversations",
                headers={"Authorization": "Bearer invalid_token"}
            )
            
            assert response.status_code == 401


@pytest.mark.integration
class TestAPIIntegration:
    """API集成测试"""
    
    def test_complete_chat_flow(self):
        """测试完整的聊天流程"""
        pytest.skip("需要完整的服务环境，在集成测试中运行")
    
    def test_document_processing_flow(self):
        """测试文档处理流程"""
        pytest.skip("需要完整的服务环境，在集成测试中运行")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])