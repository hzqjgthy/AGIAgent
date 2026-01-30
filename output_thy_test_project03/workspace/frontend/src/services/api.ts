import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器
api.interceptors.request.use(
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
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // 处理未授权
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// 聊天API
export const chatApi = {
  sendMessage: async (data: {
    message: string
    conversation_id?: string
    use_graphrag?: boolean
  }) => {
    return api.post('/api/chat/completions', data)
  },

  getHistory: async (conversation_id: string) => {
    return api.get(`/api/chat/history/${conversation_id}`)
  },

  getConversations: async () => {
    return api.get('/api/chat/conversations')
  }
}

// 知识库API
export const knowledgeApi = {
  getStats: async () => {
    return api.get('/api/knowledge/stats')
  },

  search: async (query: string) => {
    return api.post('/api/knowledge/search', { query })
  },

  addDocument: async (data: {
    id: string
    title: string
    content: string
    metadata?: any
  }) => {
    return api.post('/api/knowledge/documents', data)
  },

  deleteDocument: async (doc_id: string) => {
    return api.delete(`/api/knowledge/documents/${doc_id}`)
  },

  clear: async () => {
    return api.delete('/api/knowledge/clear')
  },

  upload: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/api/knowledge/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
  },

  // GraphRAG相关
  getGraphStats: async () => {
    return api.get('/api/knowledge/graph/stats')
  },

  queryGraph: async (query: string) => {
    return api.post('/api/knowledge/graph/query', { query })
  }
}

// 管理员API
export const adminApi = {
  getUsers: async () => {
    return api.get('/api/admin/users')
  },

  addUser: async (data: {
    username: string
    email: string
    password: string
    role: string
  }) => {
    return api.post('/api/admin/users', data)
  },

  deleteUser: async (user_id: string) => {
    return api.delete(`/api/admin/users/${user_id}`)
  },

  getConversations: async () => {
    return api.get('/api/admin/conversations')
  },

  getStats: async () => {
    return api.get('/api/admin/stats')
  },

  updateSettings: async (settings: any) => {
    return api.put('/api/admin/settings', settings)
  }
}

// 健康检查
export const healthApi = {
  check: async () => {
    return api.get('/health')
  }
}

export default api