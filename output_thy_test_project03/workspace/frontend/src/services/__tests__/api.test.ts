/**
 * API服务测试
 * 测试前端API调用功能
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { chatApi, knowledgeApi, adminApi } from '../api'
import axios from 'axios'

// Mock axios
vi.mock('axios')

describe('Chat API', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('should send message successfully', async () => {
    const mockResponse = {
      data: {
        response: '测试回复',
        approach: 'rag'
      }
    }
    vi.mocked(axios.post).mockResolvedValue(mockResponse)

    const result = await chatApi.sendMessage({
      message: '你好',
      use_graphrag: false
    })

    expect(result.data).toEqual(mockResponse.data)
    expect(axios.post).toHaveBeenCalledWith('/api/chat/completions', {
      message: '你好',
      use_graphrag: false
    })
  })

  it('should get conversation history', async () => {
    const mockResponse = {
      data: {
        messages: [
          { role: 'user', content: '你好' },
          { role: 'assistant', content: '你好！' }
        ]
      }
    }
    vi.mocked(axios.get).mockResolvedValue(mockResponse)

    const result = await chatApi.getHistory('conv_001')

    expect(result.data).toEqual(mockResponse.data)
    expect(axios.get).toHaveBeenCalledWith('/api/chat/history/conv_001')
  })

  it('should get all conversations', async () => {
    const mockResponse = {
      data: {
        conversations: [
          { id: 'conv_001', message_count: 5 },
          { id: 'conv_002', message_count: 3 }
        ]
      }
    }
    vi.mocked(axios.get).mockResolvedValue(mockResponse)

    const result = await chatApi.getConversations()

    expect(result.data).toEqual(mockResponse.data)
  })
})

describe('Knowledge API', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('should get knowledge base stats', async () => {
    const mockResponse = {
      data: {
        vector_database: { document_count: 100 },
        graph_database: { node_count: 50, relationship_count: 80 }
      }
    }
    vi.mocked(axios.get).mockResolvedValue(mockResponse)

    const result = await knowledgeApi.getStats()

    expect(result.data).toEqual(mockResponse.data)
    expect(axios.get).toHaveBeenCalledWith('/api/knowledge/stats')
  })

  it('should search documents', async () => {
    const mockResponse = {
      data: {
        results: [
          { id: 'doc_001', content: '测试文档' }
        ],
        count: 1
      }
    }
    vi.mocked(axios.post).mockResolvedValue(mockResponse)

    const result = await knowledgeApi.search('测试')

    expect(result.data).toEqual(mockResponse.data)
    expect(axios.post).toHaveBeenCalledWith('/api/knowledge/search', {
      query: '测试'
    })
  })

  it('should add document', async () => {
    const mockResponse = {
      data: { success: true }
    }
    vi.mocked(axios.post).mockResolvedValue(mockResponse)

    const docData = {
      id: 'doc_001',
      title: '测试文档',
      content: '文档内容',
      metadata: { source: 'test' }
    }

    await knowledgeApi.addDocument(docData)

    expect(axios.post).toHaveBeenCalledWith('/api/knowledge/documents', docData)
  })

  it('should delete document', async () => {
    vi.mocked(axios.delete).mockResolvedValue({ data: { success: true } })

    await knowledgeApi.deleteDocument('doc_001')

    expect(axios.delete).toHaveBeenCalledWith('/api/knowledge/documents/doc_001')
  })

  it('should clear knowledge base', async () => {
    vi.mocked(axios.delete).mockResolvedValue({ data: { success: true } })

    await knowledgeApi.clear()

    expect(axios.delete).toHaveBeenCalledWith('/api/knowledge/clear')
  })

  it('should get graph stats', async () => {
    const mockResponse = {
      data: {
        node_count: 50,
        relationship_count: 80
      }
    }
    vi.mocked(axios.get).mockResolvedValue(mockResponse)

    const result = await knowledgeApi.getGraphStats()

    expect(result.data).toEqual(mockResponse.data)
    expect(axios.get).toHaveBeenCalledWith('/api/knowledge/graph/stats')
  })

  it('should query graph', async () => {
    const mockResponse = {
      data: {
        results: [
          { entity: '用户A', relationship: 'PARTNER', target: '用户B' }
        ]
      }
    }
    vi.mocked(axios.post).mockResolvedValue(mockResponse)

    const result = await knowledgeApi.queryGraph('用户A')

    expect(result.data).toEqual(mockResponse.data)
  })
})

describe('Admin API', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('should get users', async () => {
    const mockResponse = {
      data: {
        users: [
          { id: '1', username: 'admin', email: 'admin@example.com' }
        ]
      }
    }
    vi.mocked(axios.get).mockResolvedValue(mockResponse)

    const result = await adminApi.getUsers()

    expect(result.data).toEqual(mockResponse.data)
    expect(axios.get).toHaveBeenCalledWith('/api/admin/users')
  })

  it('should add user', async () => {
    const userData = {
      username: 'testuser',
      email: 'test@example.com',
      password: 'password123',
      role: 'user'
    }
    vi.mocked(axios.post).mockResolvedValue({ data: { success: true } })

    await adminApi.addUser(userData)

    expect(axios.post).toHaveBeenCalledWith('/api/admin/users', userData)
  })

  it('should delete user', async () => {
    vi.mocked(axios.delete).mockResolvedValue({ data: { success: true } })

    await adminApi.deleteUser('user_001')

    expect(axios.delete).toHaveBeenCalledWith('/api/admin/users/user_001')
  })

  it('should get system stats', async () => {
    const mockResponse = {
      data: {
        total_users: 100,
        total_conversations: 500,
        total_messages: 5000
      }
    }
    vi.mocked(axios.get).mockResolvedValue(mockResponse)

    const result = await adminApi.getStats()

    expect(result.data).toEqual(mockResponse.data)
  })

  it('should update settings', async () => {
    const settings = {
      app_name: '智能客服系统',
      max_session_time: 30
    }
    vi.mocked(axios.put).mockResolvedValue({ data: { success: true } })

    await adminApi.updateSettings(settings)

    expect(axios.put).toHaveBeenCalledWith('/api/admin/settings', settings)
  })
})