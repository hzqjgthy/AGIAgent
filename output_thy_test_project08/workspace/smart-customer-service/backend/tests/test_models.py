import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.conversation import Conversation, Message
from app.models.knowledge import Document, KnowledgeChunk
from app.models.graph_entity import GraphEntity, GraphRelation

@pytest.mark.asyncio
async def test_create_user(db_session: AsyncSession):
    """测试创建用户"""
    user = User(
        username='testuser',
        email='test@example.com',
        hashed_password='hashed_password_here'
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    
    assert user.id is not None
    assert user.username == 'testuser'
    assert user.email == 'test@example.com'

@pytest.mark.asyncio
async def test_create_conversation(db_session: AsyncSession):
    """测试创建对话"""
    conversation = Conversation(
        title='测试对话',
        status='active'
    )
    db_session.add(conversation)
    await db_session.commit()
    await db_session.refresh(conversation)
    
    assert conversation.id is not None
    assert conversation.title == '测试对话'
    assert conversation.status == 'active'

@pytest.mark.asyncio
async def test_conversation_messages_relation(db_session: AsyncSession):
    """测试对话和消息的关系"""
    # 创建对话
    conversation = Conversation(title='关系测试', status='active')
    db_session.add(conversation)
    await db_session.flush()
    
    # 创建消息
    message1 = Message(
        conversation_id=conversation.id,
        role='user',
        content='你好'
    )
    message2 = Message(
        conversation_id=conversation.id,
        role='assistant',
        content='你好！有什么可以帮助您的吗？'
    )
    db_session.add_all([message1, message2])
    await db_session.commit()
    await db_session.refresh(conversation)
    
    assert len(conversation.messages) == 2

@pytest.mark.asyncio
async def test_create_document(db_session: AsyncSession):
    """测试创建文档"""
    document = Document(
        title='测试文档',
        filename='test.pdf',
        file_path='/uploads/test.pdf',
        file_size=1024,
        category='测试',
        status='processing'
    )
    db_session.add(document)
    await db_session.commit()
    await db_session.refresh(document)
    
    assert document.id is not None
    assert document.title == '测试文档'
    assert document.status == 'processing'

@pytest.mark.asyncio
async def test_document_chunks(db_session: AsyncSession):
    """测试文档和知识块的关系"""
    # 创建文档
    document = Document(
        title='分块测试',
        filename='chunk_test.txt',
        file_path='/uploads/chunk_test.txt',
        file_size=512,
        status='completed'
    )
    db_session.add(document)
    await db_session.flush()
    
    # 创建知识块
    chunk1 = KnowledgeChunk(
        document_id=document.id,
        chunk_index=0,
        content='这是第一个知识块',
        vector_id='vec_001'
    )
    chunk2 = KnowledgeChunk(
        document_id=document.id,
        chunk_index=1,
        content='这是第二个知识块',
        vector_id='vec_002'
    )
    db_session.add_all([chunk1, chunk2])
    await db_session.commit()
    await db_session.refresh(document)
    
    assert document.chunk_count == 2

@pytest.mark.asyncio
async def test_graph_entity(db_session: AsyncSession):
    """测试图实体"""
    entity = GraphEntity(
        entity_name='RAG',
        entity_type='技术',
        description='检索增强生成',
        doc_id='doc_001'
    )
    db_session.add(entity)
    await db_session.commit()
    await db_session.refresh(entity)
    
    assert entity.id is not None
    assert entity.entity_name == 'RAG'

@pytest.mark.asyncio
async def test_graph_relation(db_session: AsyncSession):
    """测试图关系"""
    # 创建实体
    entity1 = GraphEntity(
        entity_name='AI',
        entity_type='领域',
        description='人工智能'
    )
    entity2 = GraphEntity(
        entity_name='ML',
        entity_type='技术',
        description='机器学习'
    )
    db_session.add_all([entity1, entity2])
    await db_session.flush()
    
    # 创建关系
    relation = GraphRelation(
        source_entity_id=entity1.id,
        target_entity_id=entity2.id,
        relation_type='包含',
        weight=1.0
    )
    db_session.add(relation)
    await db_session.commit()
    await db_session.refresh(relation)
    
    assert relation.id is not None
    assert relation.relation_type == '包含'

@pytest.mark.asyncio
async def test_cascade_delete_conversation(db_session: AsyncSession):
    """测试级联删除对话"""
    # 创建对话和消息
    conversation = Conversation(title='级联删除测试', status='active')
    db_session.add(conversation)
    await db_session.flush()
    
    message = Message(
        conversation_id=conversation.id,
        role='user',
        content='测试消息'
    )
    db_session.add(message)
    await db_session.commit()
    
    # 删除对话
    await db_session.delete(conversation)
    await db_session.commit()
    
    # 验证消息也被删除
    remaining_messages = await db_session.execute(
        select(Message).where(Message.conversation_id == conversation.id)
    )
    assert len(remaining_messages.scalars().all()) == 0

@pytest.mark.asyncio
async def test_document_status_update(db_session: AsyncSession):
    """测试文档状态更新"""
    document = Document(
        title='状态更新测试',
        filename='status_test.txt',
        file_path='/uploads/status_test.txt',
        file_size=256,
        status='processing'
    )
    db_session.add(document)
    await db_session.commit()
    await db_session.refresh(document)
    
    # 更新状态
    document.status = 'completed'
    document.chunk_count = 5
    await db_session.commit()
    await db_session.refresh(document)
    
    assert document.status == 'completed'
    assert document.chunk_count == 5