"""
RAG服务测试模块
测试检索增强生成的核心功能
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from app.services.rag import RAGService
from app.core.config import settings


@pytest.fixture
def mock_chroma_client():
    """模拟ChromaDB客户端"""
    with patch('app.services.rag.rag_service.chromadb.Client') as mock:
        client = mock.return_value
        yield client


@pytest.fixture
def mock_openai():
    """模拟OpenAI客户端"""
    with patch('app.services.rag.rag_service.OpenAI') as mock:
        yield mock


@pytest.fixture
def rag_service(mock_chroma_client, mock_openai):
    """创建RAG服务实例"""
    service = RAGService()
    return service


class TestRAGService:
    """RAG服务测试类"""
    
    def test_init_rag_service(self, rag_service):
        """测试RAG服务初始化"""
        assert rag_service is not None
        assert rag_service.collection is not None
        assert rag_service.embeddings is not None
    
    def test_add_documents(self, rag_service, mock_chroma_client):
        """测试添加文档到知识库"""
        # 准备测试数据
        documents = [
            "智能客服系统可以帮助用户快速解决问题。",
            "RAG技术结合了检索和生成的优势。"
        ]
        metadatas = [
            {"source": "test1.txt", "page": 1},
            {"source": "test2.txt", "page": 1}
        ]
        
        # 模拟添加文档
        mock_collection = mock_chroma_client.get_collection.return_value
        mock_collection.add.return_value = None
        
        # 执行测试
        try:
            rag_service.add_documents(documents, metadatas)
            assert True  # 如果没有异常则通过
        except Exception as e:
            pytest.fail(f"添加文档失败: {e}")
    
    def test_search_documents(self, rag_service, mock_chroma_client):
        """测试搜索相关文档"""
        # 模拟查询结果
        mock_results = {
            'documents': [['相关文档1', '相关文档2']],
            'metadatas': [[{'source': 'test.txt'}, {'source': 'test.txt'}]],
            'distances': [[0.1, 0.2]]
        }
        
        mock_collection = mock_chroma_client.get_collection.return_value
        mock_collection.query.return_value = mock_results
        
        # 执行搜索
        results = rag_service.search("智能客服", top_k=2)
        
        # 验证结果
        assert len(results) == 2
        assert 'content' in results[0]
        assert 'metadata' in results[0]
        assert 'score' in results[0]
    
    def test_generate_answer(self, rag_service, mock_openai):
        """测试生成答案"""
        # 模拟OpenAI响应
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "这是一个测试答案。"
        
        mock_client = mock_openai.return_value
        mock_client.chat.completions.create.return_value = mock_response
        
        # 执行生成
        context = "相关上下文信息"
        question = "什么是智能客服？"
        
        answer = rag_service.generate_answer(context, question)
        
        # 验证结果
        assert answer is not None
        assert isinstance(answer, str)
        assert len(answer) > 0
    
    def test_delete_documents(self, rag_service, mock_chroma_client):
        """测试删除文档"""
        mock_collection = mock_chroma_client.get_collection.return_value
        mock_collection.delete.return_value = None
        
        # 执行删除
        try:
            rag_service.delete_documents({"source": "test.txt"})
            assert True
        except Exception as e:
            pytest.fail(f"删除文档失败: {e}")
    
    def test_search_with_empty_query(self, rag_service):
        """测试空查询处理"""
        with pytest.raises(ValueError):
            rag_service.search("")
    
    def test_generate_answer_with_empty_context(self, rag_service):
        """测试空上下文处理"""
        with pytest.raises(ValueError):
            rag_service.generate_answer("", "test question")
    
    def test_batch_add_documents(self, rag_service, mock_chroma_client):
        """测试批量添加文档"""
        # 准备大量文档
        documents = [f"测试文档 {i}" for i in range(100)]
        metadatas = [{"source": f"test{i}.txt"} for i in range(100)]
        
        mock_collection = mock_chroma_client.get_collection.return_value
        mock_collection.add.return_value = None
        
        # 执行批量添加
        try:
            rag_service.add_documents(documents, metadatas)
            assert True
        except Exception as e:
            pytest.fail(f"批量添加文档失败: {e}")


@pytest.mark.integration
class TestRAGIntegration:
    """RAG集成测试（需要实际的服务）"""
    
    def test_end_to_end_rag_flow(self):
        """测试完整的RAG流程"""
        # 这个测试需要实际的ChromaDB和OpenAI服务
        # 在CI/CD环境中应该被跳过
        pytest.skip("需要实际服务，在集成测试中运行")
    
    def test_performance_large_dataset(self):
        """测试大数据集性能"""
        pytest.skip("性能测试，单独运行")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])