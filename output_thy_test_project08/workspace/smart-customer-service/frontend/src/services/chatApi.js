import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message = error.response?.data?.detail || error.message || '请求失败'
    console.error('API Error:', message)
    return Promise.reject(new Error(message))
  }
)

export const chatApi = {
  // 发送消息
  sendMessage: async (sessionId, content, useGraphRAG = false) => {
    return await apiClient.post('/api/chat/send', {
      session_id: sessionId,
      content,
      use_graphrag: useGraphRAG
    })
  },

  // 获取对话列表
  getConversations: async () => {
    return await apiClient.get('/api/chat/conversations')
  },

  // 获取对话历史
  getConversationMessages: async (sessionId) => {
    return await apiClient.get(`/api/chat/conversations/${sessionId}/messages`)
  },

  // 创建新对话
  createConversation: async (title) => {
    return await apiClient.post('/api/chat/conversations', { title })
  },

  // 更新对话状态
  updateConversationStatus: async (sessionId, status) => {
    return await apiClient.patch(`/api/chat/conversations/${sessionId}`, { status })
  },

  // 删除对话
  deleteConversation: async (sessionId) => {
    return await apiClient.delete(`/api/chat/conversations/${sessionId}`)
  }
}