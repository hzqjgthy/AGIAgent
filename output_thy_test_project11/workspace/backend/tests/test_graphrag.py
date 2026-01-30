"""
GraphRAG服务测试模块
测试知识图谱增强生成的核心功能
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from app.services.graph import GraphRAGService
from neo4j import GraphDatabase


@pytest.fixture
def mock_neo4j_driver():
    """模拟Neo4j驱动"""
    with patch('app.services.graph.graphrag_service.GraphDatabase.driver') as mock:
        driver = mock.return_value
        yield driver


@pytest.fixture
def mock_openai():
    """模拟OpenAI客户端"""
    with patch('app.services.graph.graphrag_service.OpenAI') as mock:
        yield mock


@pytest.fixture
def graphrag_service(mock_neo4j_driver, mock_openai):
    """创建GraphRAG服务实例"""
    service = GraphRAGService()
    return service


class TestGraphRAGService:
    """GraphRAG服务测试类"""
    
    def test_init_graphrag_service(self, graphrag_service):
        """测试GraphRAG服务初始化"""
        assert graphrag_service is not None
        assert graphrag_driver is not None
    
    def test_create_entity_node(self, graphrag_service, mock_neo4j_driver):
        """测试创建实体节点"""
        # 模拟会话和结果
        mock_session = mock_neo4j_driver.session.return_value.__enter__.return_value
        mock_result = MagicMock()
        mock_result.data.return_value = [{"entity": {"name": "测试实体"}}]
        mock_session.run.return_value = mock_result
        
        # 执行创建
        entity_data = {
            "name": "测试实体",
            "type": "概念",
            "description": "这是一个测试实体"
        }
        
        try:
            result = graphrag_service.create_entity(entity_data)
            assert result is not None
        except Exception as e:
            pytest.fail(f"创建实体节点失败: {e}")
    
    def test_create_relationship(self, graphrag_service, mock_neo4j_driver):
        """测试创建关系"""
        mock_session = mock_neo4j_driver.session.return_value.__enter__.return_value
        mock_result = MagicMock()
        mock_result.data.return_value = [{"r": {"type": "RELATED_TO"}}]
        mock_session.run.return_value = mock_result
        
        # 执行创建关系
        try:
            result = graphrag_service.create_relationship(
                from_entity="实体1",
                to_entity="实体2",
                relation_type="RELATED_TO",
                properties={"strength": 0.8}
            )
            assert result is not None
        except Exception as e:
            pytest.fail(f"创建关系失败: {e}")
    
    def test_search_entities(self, graphrag_service, mock_neo4j_driver):
        """测试搜索实体"""
        # 模拟查询结果
        mock_session = mock_neo4j_driver.session.return_value.__enter__.return_value
        mock_result = MagicMock()
        mock_result.data.return_value = [
            {"e": {"name": "智能客服", "type": "系统"}},
            {"e": {"name": "RAG", "type": "技术"}}
        ]
        mock_session.run.return_value = mock_result
        
        # 执行搜索
        entities = graphrag_service.search_entities("智能", limit=10)
        
        # 验证结果
        assert len(entities) > 0
        assert 'name' in entities[0]
        assert 'type' in entities[0]
    
    def test_get_subgraph(self, graphrag_service, mock_neo4j_driver):
        """测试获取子图"""
        # 模拟子图数据
        mock_session = mock_neo4j_driver.session.return_value.__enter__.return_value
        mock_result = MagicMock()
        mock_result.data.return_value = [
            {
                "nodes": [{"name": "中心实体", "type": "概念"}],
                "relationships": [{"from": "中心实体", "to": "相关实体", "type": "LINKS_TO"}]
            }
        ]
        mock_session.run.return_value = mock_result
        
        # 执行获取子图
        subgraph = graphrag_service.get_subgraph("中心实体", radius=2)
        
        # 验证结果
        assert subgraph is not None
        assert 'nodes' in subgraph
        assert 'relationships' in subgraph
    
    def test_extract_knowledge_graph(self, graphrag_service, mock_openai):
        """测试从文本中提取知识图谱"""
        # 模拟OpenAI响应
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = '''
        {
            "entities": [
                {"name": "智能客服", "type": "系统"},
                {"name": "RAG", "type": "技术"}
            ],
            "relationships": [
                {"from": "智能客服", "to": "RAG", "type": "使用"}
            ]
        }
        '''
        
        mock_client = mock_openai.return_value
        mock_client.chat.completions.create.return_value = mock_response
        
        # 执行提取
        text = "智能客服系统使用了RAG技术来提供更好的服务。"
        kg = graphrag_service.extract_knowledge_graph(text)
        
        # 验证结果
        assert kg is not None
        assert 'entities' in kg
        assert 'relationships' in kg
    
    def test_graph_rag_query(self, graphrag_service, mock_neo4j_driver, mock_openai):
        """测试图谱增强查询"""
        # 模拟子图查询
        mock_session = mock_neo4j_driver.session.return_value.__enter__.return_value
        mock_result = MagicMock()
        mock_result.data.return_value = [
            {
                "context": "智能客服使用RAG技术",
                "entities": ["智能客服", "RAG"]
            }
        ]
        mock_session.run.return_value = mock_result
        
        # 模拟OpenAI响应
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "智能客服利用RAG技术提供精准的答案。"
        
        mock_client = mock_openai.return_value
        mock_client.chat.completions.create.return_value = mock_response
        
        # 执行查询
        answer = graphrag_service.graph_rag_query("智能客服如何工作？")
        
        # 验证结果
        assert answer is not None
        assert isinstance(answer, str)
        assert len(answer) > 0
    
    def test_get_entity_statistics(self, graphrag_service, mock_neo4j_driver):
        """测试获取实体统计信息"""
        mock_session = mock_neo4j_driver.session.return_value.__enter__.return_value
        mock_result = MagicMock()
        mock_result.data.return_value = [
            {"entity_type": "概念", "count": 150},
            {"entity_type": "人物", "count": 50}
        ]
        mock_session.run.return_value = mock_result
        
        # 执行统计
        stats = graphrag_service.get_entity_statistics()
        
        # 验证结果
        assert stats is not None
        assert len(stats) > 0
    
    def test_find_shortest_path(self, graphrag_service, mock_neo4j_driver):
        """测试查找最短路径"""
        mock_session = mock_neo4j_driver.session.return_value.__enter__.return_value
        mock_result = MagicMock()
        mock_result.data.return_value = [
            {
                "path": [
                    {"name": "实体A"},
                    {"name": "实体B"},
                    {"name": "实体C"}
                ]
            }
        ]
        mock_session.run.return_value = mock_result
        
        # 执行路径查找
        path = graphrag_service.find_shortest_path("实体A", "实体C")
        
        # 验证结果
        assert path is not None
        assert len(path) > 0
    
    def test_get_neighbors(self, graphrag_service, mock_neo4j_driver):
        """测试获取邻居节点"""
        mock_session = mock_neo4j_driver.session.return_value.__enter__.return_value
        mock_result = MagicMock()
        mock_result.data.return_value = [
            {"neighbor": {"name": "邻居1", "type": "相关"}},
            {"neighbor": {"name": "邻居2", "type": "相关"}}
        ]
        mock_session.run.return_value = mock_result
        
        # 执行获取邻居
        neighbors = graphrag_service.get_neighbors("中心实体")
        
        # 验证结果
        assert neighbors is not None
        assert len(neighbors) > 0


@pytest.mark.integration
class TestGraphRAGIntegration:
    """GraphRAG集成测试"""
    
    def test_end_to_end_graphrag_flow(self):
        """测试完整的GraphRAG流程"""
        pytest.skip("需要实际Neo4j服务，在集成测试中运行")
    
    def test_large_knowledge_graph_performance(self):
        """测试大规模知识图谱性能"""
        pytest.skip("性能测试，单独运行")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])