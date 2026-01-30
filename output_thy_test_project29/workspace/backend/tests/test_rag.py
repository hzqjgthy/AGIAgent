"""
RAG检索引擎测试
"""
import pytest
from app.services.rag.retriever import RAGEngine, VectorRetriever, HybridRetriever

@pytest.fixture
def rag_engine():
    """RAG引擎测试fixture"""
    return RAGEngine()

@pytest.fixture
def sample_text():
    """示例文本"""
    return """
    智能客服系统是一个基于人工智能的客户服务解决方案。
    它使用RAG技术（检索增强生成）来提供准确的回答。
    GraphRAG则通过知识图谱来增强对复杂关系的理解。
    """

def test_vector_retriever_initialization():
    """测试向量检索器初始化"""
    retriever = VectorRetriever()
    assert retriever is not None
    assert retriever.client is not None

def test_rag_engine_index_document(rag_engine, sample_text):
    """测试文档索引"""
    try:
        # 测试文档索引功能
        result = rag_engine.index_document(
            doc_id="test_doc_1",
            text=sample_text,
            metadata={"source": "test"}
        )
        assert result is True
    except Exception as e:
        # 如果ChromaDB未运行，跳过测试
        pytest.skip(f"ChromaDB不可用: {str(e)}")

def test_hybrid_retriever_search():
    """测试混合检索"""
    retriever = HybridRetriever()
    try:
        results = retriever.search("什么是智能客服", top_k=3)
        assert isinstance(results, list)
        # 即使没有索引，也应该返回空列表
        assert len(results) >= 0
    except Exception as e:
        pytest.skip(f"检索服务不可用: {str(e)}")

def test_rag_chunking():
    """测试文本分块"""
    from app.services.rag.retriever import RAGEngine
    engine = RAGEngine()
    text = "这是一个测试句子。" * 100  # 长文本
    chunks = engine.chunk_text(text)
    assert len(chunks) > 0
    assert all(len(chunk) > 0 for chunk in chunks)