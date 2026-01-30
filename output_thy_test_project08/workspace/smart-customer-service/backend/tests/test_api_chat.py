import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_conversation(client: AsyncClient):
    """测试创建对话"""
    response = await client.post(
        '/api/chat/conversations',
        json={'title': '新对话测试'}
    )
    assert response.status_code == 200
    data = response.json()
    assert 'id' in data
    assert data['title'] == '新对话测试'
    assert data['status'] == 'active'

@pytest.mark.asyncio
async def test_get_conversations(client: AsyncClient):
    """测试获取对话列表"""
    # 先创建一个对话
    await client.post(
        '/api/chat/conversations',
        json={'title': '对话列表测试'}
    )
    
    # 获取列表
    response = await client.get('/api/chat/conversations')
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

@pytest.mark.asyncio
async def test_send_message(client: AsyncClient):
    """测试发送消息"""
    # 创建对话
    conv_response = await client.post(
        '/api/chat/conversations',
        json={'title': '消息测试'}
    )
    conversation_id = conv_response.json()['id']
    
    # 发送消息
    response = await client.post(
        '/api/chat/send',
        json={
            'session_id': conversation_id,
            'content': '你好，请介绍一下系统的功能',
            'use_graphrag': False
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert 'answer' in data
    assert 'sources' in data
    assert len(data['answer']) > 0

@pytest.mark.asyncio
async def test_send_message_with_graphrag(client: AsyncClient):
    """测试使用GraphRAG发送消息"""
    # 创建对话
    conv_response = await client.post(
        '/api/chat/conversations',
        json={'title': 'GraphRAG测试'}
    )
    conversation_id = conv_response.json()['id']
    
    # 发送消息（启用GraphRAG）
    response = await client.post(
        '/api/chat/send',
        json={
            'session_id': conversation_id,
            'content': '什么是RAG？',
            'use_graphrag': True
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert 'answer' in data
    assert 'graph_context' in data

@pytest.mark.asyncio
async def test_get_conversation_messages(client: AsyncClient):
    """测试获取对话历史"""
    # 创建对话
    conv_response = await client.post(
        '/api/chat/conversations',
        json={'title': '历史记录测试'}
    )
    conversation_id = conv_response.json()['id']
    
    # 发送一条消息
    await client.post(
        '/api/chat/send',
        json={
            'session_id': conversation_id,
            'content': '测试消息',
            'use_graphrag': False
        }
    )
    
    # 获取历史记录
    response = await client.get(f'/api/chat/conversations/{conversation_id}/messages')
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 2  # 用户消息 + 助手回复

@pytest.mark.asyncio
async def test_update_conversation_status(client: AsyncClient):
    """测试更新对话状态"""
    # 创建对话
    conv_response = await client.post(
        '/api/chat/conversations',
        json={'title': '状态更新测试'}
    )
    conversation_id = conv_response.json()['id']
    
    # 更新状态
    response = await client.patch(
        f'/api/chat/conversations/{conversation_id}',
        json={'status': 'closed'}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data['status'] == 'closed'

@pytest.mark.asyncio
async def test_delete_conversation(client: AsyncClient):
    """测试删除对话"""
    # 创建对话
    conv_response = await client.post(
        '/api/chat/conversations',
        json={'title': '删除测试'}
    )
    conversation_id = conv_response.json()['id']
    
    # 删除对话
    response = await client.delete(f'/api/chat/conversations/{conversation_id}')
    assert response.status_code == 200
    
    # 验证删除
    get_response = await client.get(f'/api/chat/conversations/{conversation_id}/messages')
    assert get_response.status_code == 404

@pytest.mark.asyncio
async def test_invalid_session_id(client: AsyncClient):
    """测试无效的会话ID"""
    response = await client.post(
        '/api/chat/send',
        json={
            'session_id': 'non-existent-id',
            'content': '测试消息',
            'use_graphrag': False
        }
    )
    # 应该自动创建新会话或返回特定错误
    assert response.status_code in [200, 404]

@pytest.mark.asyncio
async def test_empty_message(client: AsyncClient):
    """测试空消息"""
    response = await client.post(
        '/api/chat/send',
        json={
            'session_id': 'test-id',
            'content': '',
            'use_graphrag': False
        }
    )
    assert response.status_code == 422  # Validation error