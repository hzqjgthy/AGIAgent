import pytest
from app.services.graphrag.base import GraphRAGService
from app.core.config import settings

@pytest.mark.asyncio
async def test_graphrag_service_initialization():
    """测试GraphRAG服务初始化"""
    graphrag_service = GraphRAGService()
    assert graphrag_service is not None
    assert graphrag_service.driver is not None

@pytest.mark.asyncio
async def test_create_entity():
    """测试创建实体"""
    graphrag_service = GraphRAGService()
    
    # 创建测试实体
    entity = await graphrag_service.create_entity(
        name='RAG',
        type='技术',
        description='检索增强生成技术'
    )
    
    assert entity is not None
    assert entity['name'] == 'RAG'

@pytest.mark.asyncio
async def test_create_relation():
    """测试创建关系"""
    graphrag_service = GraphRAGService()
    
    # 先创建两个实体
    await graphrag_service.create_entity('AI', '领域', '人工智能')
    await graphrag_service.create_entity('ML', '技术', '机器学习')
    
    # 创建关系
    relation = await graphrag_service.create_relation(
        from_entity='AI',
        to_entity='ML',
        relation_type='包含',
        weight=1.0
    )
    
    assert relation is not None

@pytest.mark.asyncio
async def test_build_knowledge_graph():
    """测试构建知识图谱"""
    graphrag_service = GraphRAGService()
    
    # 测试文本
    test_text = """
    RAG（Retrieval-Augmented Generation）是一种结合检索和生成的AI技术。
    GraphRAG在RAG基础上引入了知识图谱，能够更好地理解实体关系。
    Neo4j是一个流行的图数据库，常用于存储和查询知识图谱。
    """
    
    # 构建图谱
    result = await graphrag_service.build_knowledge_graph(
        text=test_text,
        doc_id='test_doc_001'
    )
    
    assert result is not None
    assert result['entities_created'] > 0
    assert result['relations_created'] > 0

@pytest.mark.asyncio
async def test_graph_retrieval():
    """测试图谱检索"""
    graphrag_service = GraphRAGService()
    
    # 先构建一些测试数据
    await graphrag_service.create_entity('Python', '语言', '编程语言')
    await graphrag_service.create_entity('JavaScript', '语言', 'Web开发语言')
    
    # 执行检索
    result = await graphrag_service.graph_retrieval('Python编程')
    assert result is not None
    assert 'entities' in result

@pytest.mark.asyncio
async def test_graph_rag_query():
    """测试GraphRAG查询"""
    graphrag_service = GraphRAGService()
    
    # 构建测试图谱
    test_text = """
    智能客服系统使用RAG技术提供准确的答案。
    系统集成了Neo4j图数据库来管理知识图谱。
    前端使用React框架，后端使用FastAPI框架。
    """
    await graphrag_service.build_knowledge_graph(test_text, 'test_doc_002')
    
    # 执行GraphRAG查询
    result = await graphrag_service.graph_rag_query(
        query='智能客服使用了哪些技术？',
        context_text='系统说明文档'
    )
    
    assert result is not None
    assert 'graph_context' in result
    assert 'entities' in result

@pytest.mark.asyncio
async def test_extract_entities_from_text():
    """测试实体提取"""
    graphrag_service = GraphRAGService()
    
    test_text = '''
    产品X是公司推出的旗舰产品，具有高性能和低成本的优势。
    客户反馈Y问题后，技术团队提供了Z解决方案。
    '''
    
    entities = await graphrag_service.extract_entities_from_text(test_text)
    assert entities is not None
    assert len(entities) > 0

@pytest.mark.asyncio
async def test_get_graph_statistics():
    """测试获取图谱统计"""
    graphrag_service = GraphRAGService()
    
    # 创建一些测试数据
    await graphrag_service.create_entity('Entity1', 'Type1', 'Description1')
    await graphrag_service.create_entity('Entity2', 'Type2', 'Description2')
    await graphrag_service.create_relation('Entity1', 'Entity2', 'RELATED')
    
    # 获取统计信息
    stats = await graphrag_service.get_statistics()
    assert stats is not None
    assert 'entity_count' in stats
    assert 'relation_count' in stats

@pytest.mark.asyncio
async def test_delete_graph_data():
    """测试删除图谱数据"""
    graphrag_service = GraphRAGService()
    
    # 创建测试实体
    await graphrag_service.create_entity('ToDelete', 'Test', 'Test Entity')
    
    # 删除实体
    success = await graphrag_service.delete_entity('ToDelete')
    assert success is True

@pytest.mark.asyncio
async def test_graph_traversal():
    """测试图谱遍历"""
    graphrag_service = GraphRAGService()
    
    # 创建测试图谱: A -> B -> C
    await graphrag_service.create_entity('NodeA', 'Test', 'Node A')
    await graphrag_service.create_entity('NodeB', 'Test', 'Node B')
    await graphrag_service.create_entity('NodeC', 'Test', 'Node C')
    await graphrag_service.create_relation('NodeA', 'NodeB', 'LINKS_TO')
    await graphrag_service.create_relation('NodeB', 'NodeC', 'LINKS_TO')
    
    # 遍历查询
    result = await graphrag_service.find_path('NodeA', 'NodeC', max_depth=3)
    assert result is not None