import pytest
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient


@pytest.mark.asyncio
async def test_chat_query_simple(client: TestClient, auth_headers: dict):
    """测试简单查询"""
    with patch('app.api.chat.llm_service') as mock_llm:
        # Mock LLM响应
        mock_llm.generate_chat.return_value = '这是一个测试回答'
        
        with patch('app.api.chat.rag_service') as mock_rag:
            # Mock RAG搜索结果
            mock_rag.search.return_value = [
                {
                    'content': '智能客服系统使用RAG技术',
                    'metadata': {'source': 'test.txt'},
                    'score': 0.95
                }
            ]
            
            response = client.post('/api/chat/query', 
                headers=auth_headers,
                json={
                    'query': '什么是RAG？',
                    'use_graph': False,
                    'conversation_id': None
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert 'answer' in data
            assert 'sources' in data
            assert 'conversation_id' in data
            assert data['graph_enhanced'] == False


@pytest.mark.asyncio
async def test_chat_query_with_graph(client: TestClient, auth_headers: dict):
    """测试图谱增强查询"""
    with patch('app.api.chat.llm_service') as mock_llm:
        mock_llm.generate_chat.return_value = '这是图谱增强的回答'
        
        with patch('app.api.chat.graphrag_service') as mock_graphrag:
            mock_graphrag.answer_with_graph.return_value = {
                'answer': '图谱增强回答',
                'entities': ['RAG', 'GraphRAG'],
                'relationships': []
            }
            
            response = client.post('/api/chat/query',
                headers=auth_headers,
                json={
                    'query': 'RAG和GraphRAG有什么区别？',
                    'use_graph': True,
                    'conversation_id': None
                }
            )
            
            assert response.status_code == 200
            data = response.json()
            assert data['graph_enhanced'] == True
            assert 'answer' in data


def test_chat_unauthorized(client: TestClient):
    """测试未授权访问"""
    response = client.post('/api/chat/query', json={
        'query': '测试',
        'use_graph': False
    })
    assert response.status_code == 401


def test_chat_conversations_list(client: TestClient, auth_headers: dict):
    """测试获取对话列表"""
    # 先创建几个对话
    for i in range(3):
        client.post('/api/chat/query',
            headers=auth_headers,
            json={
                'query': f'测试问题 {i}',
                'use_graph': False
            }
        )
    
    response = client.get('/api/chat/conversations', headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 3


def test_chat_conversation_detail(client: TestClient, auth_headers: dict):
    """测试获取对话详情"""
    # 创建对话
    create_response = client.post('/api/chat/query',
        headers=auth_headers,
        json={
            'query': '测试问题',
            'use_graph': False
        }
    )
    conversation_id = create_response.json()['conversation_id']
    
    # 获取对话详情
    response = client.get(f'/api/chat/conversations/{conversation_id}', 
        headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert 'messages' in data
    assert len(data['messages']) == 2  # 用户问题 + AI回答


def test_rate_conversation(client: TestClient, auth_headers: dict):
    """测试对话评分"""
    # 创建对话
    create_response = client.post('/api/chat/query',
        headers=auth_headers,
        json={
            'query': '测试问题',
            'use_graph': False
        }
    )
    conversation_id = create_response.json()['conversation_id']
    
    # 评分
    response = client.post(f'/api/chat/conversations/{conversation_id}/rate',
        headers=auth_headers,
        json={
            'rating': 5,
            'feedback': '回答很有帮助'
        }
    )
    assert response.status_code == 200


def test_delete_conversation(client: TestClient, auth_headers: dict):
    """测试删除对话"""
    # 创建对话
    create_response = client.post('/api/chat/query',
        headers=auth_headers,
        json={
            'query': '测试问题',
            'use_graph': False
        }
    )
    conversation_id = create_response.json()['conversation_id']
    
    # 删除对话
    response = client.delete(f'/api/chat/conversations/{conversation_id}',
        headers=auth_headers)
    assert response.status_code == 200


def test_chat_query_validation(client: TestClient, auth_headers: dict):
    """测试查询参数验证"""
    # 缺少query字段
    response = client.post('/api/chat/query',
        headers=auth_headers,
        json={
            'use_graph': False
        }
    )
    assert response.status_code == 422  # Validation error


def test_chat_conversation_pagination(client: TestClient, auth_headers: dict):
    """测试对话列表分页"""
    response = client.get('/api/chat/conversations',
        headers=auth_headers,
        params={'page': 1, 'page_size': 10}
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) <= 10