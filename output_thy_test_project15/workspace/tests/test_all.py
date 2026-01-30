"""
智能客服系统完整测试套件
测试所有核心功能：认证、聊天、知识库、图谱、管理员
"""

import asyncio
import pytest
import httpx
from typing import Dict, Any, Optional
import json
import time


class TestConfig:
    """测试配置"""
    BASE_URL = "http://localhost:8000"
    ADMIN_USERNAME = "admin"
    ADMIN_PASSWORD = "admin123"
    TEST_USER_USERNAME = "testuser"
    TEST_USER_PASSWORD = "testpass123"
    
    # 测试数据
    TEST_KB_NAME = "测试知识库"
    TEST_KB_DESC = "用于自动化测试的知识库"
    TEST_QUERY = "什么是人工智能？"


class APIClient:
    """API客户端封装"""
    
    def __init__(self, base_url: str = TestConfig.BASE_URL):
        self.base_url = base_url
        self.token: Optional[str] = None
        self.client = httpx.Client(timeout=30.0)
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers
    
    def get(self, path: str, **kwargs) -> httpx.Response:
        """GET请求"""
        return self.client.get(
            f"{self.base_url}{path}",
            headers=self._get_headers(),
            **kwargs
        )
    
    def post(self, path: str, **kwargs) -> httpx.Response:
        """POST请求"""
        return self.client.post(
            f"{self.base_url}{path}",
            headers=self._get_headers(),
            **kwargs
        )
    
    def put(self, path: str, **kwargs) -> httpx.Response:
        """PUT请求"""
        return self.client.put(
            f"{self.base_url}{path}",
            headers=self._get_headers(),
            **kwargs
        )
    
    def delete(self, path: str, **kwargs) -> httpx.Response:
        """DELETE请求"""
        return self.client.delete(
            f"{self.base_url}{path}",
            headers=self._get_headers(),
            **kwargs
        )
    
    def set_token(self, token: str):
        """设置认证令牌"""
        self.token = token
    
    def close(self):
        """关闭客户端"""
        self.client.close()


class TestAuthentication:
    """认证模块测试"""
    
    def __init__(self, client: APIClient):
        self.client = client
    
    def test_register(self) -> bool:
        """测试用户注册"""
        print("\n[测试] 用户注册...")
        
        try:
            # 先删除可能存在的测试用户
            self.client.delete(f"/auth/users/{TestConfig.TEST_USER_USERNAME}")
        except:
            pass
        
        response = self.client.post(
            "/auth/register",
            json={
                "username": TestConfig.TEST_USER_USERNAME,
                "email": "test@example.com",
                "password": TestConfig.TEST_USER_PASSWORD
            }
        )
        
        if response.status_code in [200, 201]:
            print("✅ 用户注册成功")
            return True
        else:
            print(f"❌ 用户注册失败: {response.status_code} - {response.text}")
            return False
    
    def test_login(self) -> Optional[str]:
        """测试用户登录"""
        print("\n[测试] 用户登录...")
        
        response = self.client.post(
            "/auth/login",
            data={
                "username": TestConfig.ADMIN_USERNAME,
                "password": TestConfig.ADMIN_PASSWORD
            }
        )
        
        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token")
            if token:
                self.client.set_token(token)
                print("✅ 用户登录成功")
                return token
            else:
                print("❌ 登录响应中没有token")
                return None
        else:
            print(f"❌ 用户登录失败: {response.status_code} - {response.text}")
            return None
    
    def test_get_current_user(self) -> bool:
        """测试获取当前用户信息"""
        print("\n[测试] 获取当前用户信息...")
        
        response = self.client.get("/auth/me")
        
        if response.status_code == 200:
            user = response.json()
            print(f"✅ 获取用户信息成功: {user.get('username')}")
            return True
        else:
            print(f"❌ 获取用户信息失败: {response.status_code}")
            return False


class TestKnowledgeBase:
    """知识库模块测试"""
    
    def __init__(self, client: APIClient):
        self.client = client
        self.kb_id: Optional[int] = None
    
    def test_create_knowledge_base(self) -> bool:
        """测试创建知识库"""
        print("\n[测试] 创建知识库...")
        
        response = self.client.post(
            "/knowledge/knowledge-bases",
            json={
                "name": TestConfig.TEST_KB_NAME,
                "description": TestConfig.TEST_KB_DESC
            }
        )
        
        if response.status_code in [200, 201]:
            kb = response.json()
            self.kb_id = kb.get("id")
            print(f"✅ 创建知识库成功: ID={self.kb_id}")
            return True
        else:
            print(f"❌ 创建知识库失败: {response.status_code} - {response.text}")
            return False
    
    def test_list_knowledge_bases(self) -> bool:
        """测试列出知识库"""
        print("\n[测试] 列出知识库...")
        
        response = self.client.get("/knowledge/knowledge-bases")
        
        if response.status_code == 200:
            kbs = response.json()
            print(f"✅ 列出知识库成功: 共{len(kbs)}个知识库")
            return True
        else:
            print(f"❌ 列出知识库失败: {response.status_code}")
            return False
    
    def test_upload_document(self) -> bool:
        """测试上传文档（模拟）"""
        print("\n[测试] 上传文档...")
        
        if not self.kb_id:
            print("❌ 没有知识库ID，跳过文档上传测试")
            return False
        
        # 创建一个测试文档
        test_content = "这是一个测试文档。人工智能是计算机科学的一个分支。"
        
        response = self.client.post(
            f"/knowledge/knowledge-bases/{self.kb_id}/documents",
            files={"file": ("test.txt", test_content, "text/plain")}
        )
        
        if response.status_code in [200, 201]:
            print("✅ 上传文档成功")
            return True
        else:
            print(f"❌ 上传文档失败: {response.status_code} - {response.text}")
            return False


class TestChat:
    """聊天模块测试"""
    
    def __init__(self, client: APIClient):
        self.client = client
        self.conversation_id: Optional[int] = None
    
    def test_create_conversation(self) -> bool:
        """测试创建对话"""
        print("\n[测试] 创建对话...")
        
        response = self.client.post(
            "/chat/conversations",
            json={"title": "测试对话"}
        )
        
        if response.status_code in [200, 201]:
            conv = response.json()
            self.conversation_id = conv.get("id")
            print(f"✅ 创建对话成功: ID={self.conversation_id}")
            return True
        else:
            print(f"❌ 创建对话失败: {response.status_code} - {response.text}")
            return False
    
    def test_send_message(self) -> bool:
        """测试发送消息"""
        print("\n[测试] 发送消息...")
        
        if not self.conversation_id:
            print("❌ 没有对话ID，跳过发送消息测试")
            return False
        
        response = self.client.post(
            "/chat/chat",
            json={
                "query": TestConfig.TEST_QUERY,
                "conversation_id": self.conversation_id,
                "use_rag": True,
                "use_graph": True
            }
        )
        
        if response.status_code == 200:
            result = response.json()
            answer = result.get("answer", "")
            print(f"✅ 发送消息成功，收到回复: {answer[:50]}...")
            return True
        else:
            print(f"❌ 发送消息失败: {response.status_code} - {response.text}")
            return False
    
    def test_list_conversations(self) -> bool:
        """测试列出对话"""
        print("\n[测试] 列出对话...")
        
        response = self.client.get("/chat/conversations")
        
        if response.status_code == 200:
            convs = response.json()
            print(f"✅ 列出对话成功: 共{len(cons)}个对话")
            return True
        else:
            print(f"❌ 列出对话失败: {response.status_code}")
            return False


class TestGraph:
    """知识图谱模块测试"""
    
    def __init__(self, client: APIClient):
        self.client = client
    
    def test_graph_statistics(self) -> bool:
        """测试图谱统计"""
        print("\n[测试] 图谱统计...")
        
        response = self.client.get("/graph/statistics")
        
        if response.status_code == 200:
            stats = response.json()
            print(f"✅ 图谱统计成功: 实体数={stats.get('total_entities')}, 关系数={stats.get('total_relations')}")
            return True
        else:
            print(f"❌ 图谱统计失败: {response.status_code}")
            return False
    
    def test_graph_search(self) -> bool:
        """测试图谱搜索"""
        print("\n[测试] 图谱搜索...")
        
        response = self.client.post(
            "/graph/search",
            json={"query": "人工智能"}
        )
        
        if response.status_code == 200:
            result = response.json()
            nodes = result.get("nodes", [])
            print(f"✅ 图谱搜索成功: 找到{len(nodes)}个节点")
            return True
        else:
            print(f"❌ 图谱搜索失败: {response.status_code}")
            return False


class TestAdmin:
    """管理员模块测试"""
    
    def __init__(self, client: APIClient):
        self.client = client
    
    def test_admin_statistics(self) -> bool:
        """测试管理员统计"""
        print("\n[测试] 管理员统计...")
        
        response = self.client.get("/admin/statistics")
        
        if response.status_code == 200:
            stats = response.json()
            print(f"✅ 管理员统计成功: 用户数={stats.get('total_users')}, 对话数={stats.get('total_conversations')}")
            return True
        else:
            print(f"❌ 管理员统计失败: {response.status_code}")
            return False
    
    def test_list_users(self) -> bool:
        """测试列出用户"""
        print("\n[测试] 列出用户...")
        
        response = self.client.get("/admin/users")
        
        if response.status_code == 200:
            users = response.json()
            print(f"✅ 列出用户成功: 共{len(users.get('items', []))}个用户")
            return True
        else:
            print(f"❌ 列出用户失败: {response.status_code}")
            return False


def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("🧪 智能客服系统 - 完整测试套件")
    print("=" * 60)
    
    client = APIClient()
    results = {}
    
    try:
        # 认证测试
        auth = TestAuthentication(client)
        results["register"] = auth.test_register()
        token = auth.test_login()
        results["login"] = token is not None
        if token:
            results["get_user"] = auth.test_get_current_user()
        
        # 知识库测试
        kb = TestKnowledgeBase(client)
        results["create_kb"] = kb.test_create_knowledge_base()
        results["list_kb"] = kb.test_list_knowledge_bases()
        results["upload_doc"] = kb.test_upload_document()
        
        # 聊天测试
        chat = TestChat(client)
        results["create_conv"] = chat.test_create_conversation()
        results["send_msg"] = chat.test_send_message()
        results["list_conv"] = chat.test_list_conversations()
        
        # 图谱测试
        graph = TestGraph(client)
        results["graph_stats"] = graph.test_graph_statistics()
        results["graph_search"] = graph.test_graph_search()
        
        # 管理员测试
        admin = TestAdmin(client)
        results["admin_stats"] = admin.test_admin_statistics()
        results["list_users"] = admin.test_list_users()
        
    finally:
        client.close()
    
    # 打印测试结果
    print("\n" + "=" * 60)
    print("📊 测试结果汇总")
    print("=" * 60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
    
    print(f"\n总计: {passed}/{total} 个测试通过")
    print("=" * 60)
    
    return passed == total


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)