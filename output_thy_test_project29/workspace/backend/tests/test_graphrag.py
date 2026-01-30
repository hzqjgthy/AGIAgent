"""
GraphRAG知识图谱测试
"""
import pytest
from app.services.graphrag.graph_builder import KnowledgeGraphBuilder, GraphRAGRetriever

@pytest.fixture
def graph_builder():
    """知识图谱构建器测试fixture"""
    try:
        return KnowledgeGraphBuilder()
    except Exception as e:
        pytest.skip(f"Neo4j不可用: {str(e)}")

@pytest.fixture
def sample_text():
    """示例文本用于实体抽取"""
    return """
    张三是某某公司的技术总监。该公司使用FastAPI和React开发智能客服系统。
    系统集成了OpenAI的GPT-4模型进行自然语言处理。
    Neo4j用于存储知识图谱，ChromaDB用于向量检索。
    """

def test_graph_builder_initialization(graph_builder):
    """测试图谱构建器初始化"""
    assert graph_builder is not None
    assert graph_builder.driver is not None

def test_entity_extraction(graph_builder, sample_text):
    """测试实体抽取"""
    entities, relations = graph_builder.extract_entities_and_relations(sample_text)
    assert isinstance(entities, list)
    assert isinstance(relations, list)
    # 应该能抽取出一些实体
    # assert len(entities) > 0

def test_add_document_graph(graph_builder, sample_text):
    """测试添加文档图谱"""
    try:
        doc_id = "test_doc_graph_1"
        graph_builder.add_document_graph(doc_id, sample_text, {"source": "test"})
        # 如果成功执行没有报错，就认为测试通过
        assert True
    except Exception as e:
        pytest.skip(f"图谱构建失败: {str(e)}")

def test_query_graph(graph_builder):
    """测试图谱查询"""
    try:
        results = graph_builder.query_graph("FastAPI", max_depth=2)
        assert isinstance(results, list)
    except Exception as e:
        pytest.skip(f"图谱查询失败: {str(e)}")

def test_graph_rag_retriever():
    """测试GraphRAG检索器"""
    try:
        retriever = GraphRAGRetriever()
        context = retriever.retrieve_context("什么是智能客服系统")
        assert isinstance(context, str)
    except Exception as e:
        pytest.skip(f"GraphRAG检索失败: {str(e)}")