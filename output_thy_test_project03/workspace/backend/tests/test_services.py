"""
服务层测试
测试RAG、GraphRAG等核心服务功能
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from app.services.rag.rag_service import RAGService
from app.services.graphrag.graphrag_service import GraphRAGService
from app.services.chat_service import ChatService

class TestRAGService:
    """RAG服务测试"""
    
    @pytest.fixture
    def rag_service(self):
        """创建RAG服务实例"""
        with patch('app.services.rag.rag_service.Chroma'):
            service = RAGService()
            return service
    
    def test_initialize_rag_service(self, rag_service):
        """测试初始化RAG服务"""
        assert rag_service is not None
        assert rag_service.collection is not None
    
    @patch('app.services.rag.rag_service.embeddings')
    def test_add_document(self, mock_embeddings, rag_service):
        """测试添加文档"""
        mock_embeddings.embed_query.return_value = [0.1] * 1536
        
        result = rag_service.add_document(
            doc_id='test_001',
            content='测试文档内容',
            metadata={'source': 'test'}
        )
        
        assert result is not None
    
    @patch('app.services.rag.rag_service.embeddings')
    def test_search_similar(self, mock_embeddings, rag_service):
        """测试相似度搜索"""
        mock_embeddings.embed_query.return_value = [0.1] * 1536
        rag_service.collection.query.return_value = {
            'documents': [['测试文档']],
            'metadatas': [[{'source': 'test'}]],
            'distances': [[0.1]]
        }
        
        results = rag_service.search_similar('测试查询', top_k=5)
        
        assert results is not None
        assert 'documents' in results

class TestGraphRAGService:
    """GraphRAG服务测试"""
    
    @pytest.fixture
    def graphrag_service(self):
        """创建GraphRAG服务实例"""
        with patch('app.services.graphrag.graphrag_service.GraphDatabase'):
            service = GraphRAGService()
            return service
    
    def test_initialize_graphrag_service(self, graphrag_service):
        """测试初始化GraphRAG服务"""
        assert graphrag_service is not None
        assert graphrag_service.driver is not None
    
    def test_create_knowledge_graph(self, graphrag_service):
        """测试创建知识图谱"""
        text = '用户A和用户B是合作关系'
        
        with patch.object(graphrag_service, '_extract_entities', return_value=[
            ('用户A', 'Person'),
            ('用户B', 'Person')
        ]):
            with patch.object(graphrag_service, '_extract_relationships', return_value=[
                ('用户A', '用户B', 'PARTNER')
            ]):
                result = graphrag_service.create_knowledge_graph(text, doc_id='test_001')
                
                assert result is not None
    
    def test_query_graph(self, graphrag_service):
        """测试查询图谱"""
        with patch.object(graphrag_service, 'execute_query') as mock_query:
            mock_query.return_value = [
                {'entity': '用户A', 'type': 'Person', 'relationship': 'PARTNER'}
            ]
            
            result = graphrag_service.query_graph('用户A')
            
            assert result is not None
            assert len(result) > 0

class TestChatService:
    """聊天服务测试"""
    
    @pytest.fixture
    def chat_service(self):
        """创建聊天服务实例"""
        with patch('app.services.chat_service.RAGService'), \
             patch('app.services.chat_service.GraphRAGService'), \
             patch('app.services.chat_service.ChatOpenAI'):
            service = ChatService()
            return service
    
    @patch('app.services.chat_service.ChatOpenAI')
    def test_generate_response_rag(self, mock_llm, chat_service):
        """测试使用RAG生成回复"""
        mock_llm.return_value.invoke.return_value.content = '这是测试回复'
        
        with patch.object(chat_service.rag_service, 'search_similar', return_value={
            'documents': [['相关文档内容']]
        }):
            result = chat_service.generate_response(
                message='测试消息',
                use_graphrag=False
            )
            
            assert result is not None
            assert 'response' in result
            assert result['approach'] == 'rag'
    
    @patch('app.services.chat_service.ChatOpenAI')
    def test_generate_response_graphrag(self, mock_llm, chat_service):
        """测试使用GraphRAG生成回复"""
        mock_llm.return_value.invoke.return_value.content = '这是测试回复'
        
        with patch.object(chat_service.graphrag_service, 'query_graph', return_value=[
            {'entity': '用户A', 'relationship': 'PARTNER'}
        ]):
            result = chat_service.generate_response(
                message='用户A的关系',
                use_graphrag=True
            )
            
            assert result is not None
            assert 'response' in result
            assert result['approach'] == 'graphrag'
    
    @patch('app.services.chat_service.ChatOpenAI')
    def test_generate_response_hybrid(self, mock_llm, chat_service):
        """测试混合模式生成回复"""
        mock_llm.return_value.invoke.return_value.content = '这是测试回复'
        
        with patch.object(chat_service.rag_service, 'search_similar', return_value={
            'documents': [['相关文档']]
        }), patch.object(chat_service.graphrag_service, 'query_graph', return_value=[]):
            
            result = chat_service.generate_response(
                message='复杂问题',
                use_graphrag='auto'
            )
            
            assert result is not None
            assert result['approach'] in ['rag', 'graphrag', 'hybrid']

class TestIntegration:
    """集成测试"""
    
    @pytest.mark.asyncio
    async def test_full_chat_workflow(self):
        """测试完整聊天流程"""
        with patch('app.services.chat_service.RAGService'), \
             patch('app.services.chat_service.GraphRAGService'), \
             patch('app.services.chat_service.ChatOpenAI'):
            
            service = ChatService()
            
            # 1. 添加文档
            service.rag_service.add_document(
                doc_id='test_doc',
                content='用户A是管理员，负责系统管理',
                metadata={'source': 'manual'}
            )
            
            # 2. 创建图谱
            service.graphrag_service.create_knowledge_graph(
                '用户A管理用户B',
                doc_id='test_doc'
            )
            
            # 3. 生成回复
            with patch.object(service.llm, 'invoke') as mock_invoke:
                mock_invoke.return_value.content = '用户A是管理员'
                
                result = service.generate_response(
                    message='谁是管理员？',
                    use_graphrag=False
                )
                
                assert result['response'] == '用户A是管理员'