import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000,
})

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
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
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// 聊天API
export const chatAPI = {
  sendMessage: async (message: string, useRAG: boolean = true, useGraphRAG: boolean = true) => {
    const response = await apiClient.post('/api/v1/chat/message', {
      message,
      use_rag: useRAG,
      use_graphrag: useGraphRAG,
      history: [],
    })
    return response.data
  },
  
  searchSimilar: async (query: string) => {
    const response = await apiClient.post('/api/v1/chat/search', { query, top_k: 5 })
    return response.data
  },
  
  getHistory: async (sessionId: string) => {
    const response = await apiClient.get(`/api/v1/chat/history/${sessionId}`)
    return response.data
  },
}

// 文档API
export const documentAPI = {
  uploadDocument: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await apiClient.post('/api/v1/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },
  
  listDocuments: async () => {
    const response = await apiClient.get('/api/v1/documents/list')
    return response.data
  },
  
  deleteDocument: async (filename: string) => {
    const response = await apiClient.delete(`/api/v1/documents/${filename}`)
    return response.data
  },
}

// 知识图谱API
export const graphAPI = {
  buildGraph: async (text: string) => {
    const response = await apiClient.post('/api/v1/knowledge-graph/build', { text, auto_build: true })
    return response.data
  },
  
  createEntity: async (name: string, type: string, description: string) => {
    const response = await apiClient.post('/api/v1/knowledge-graph/entities', {
      name,
      type,
      description,
    })
    return response.data
  },
  
  queryGraph: async (query: string) => {
    const response = await apiClient.post('/api/v1/knowledge-graph/query', query)
    return response.data
  },
  
  getStats: async () => {
    const response = await apiClient.get('/api/v1/knowledge-graph/stats')
    return response.data
  },
}

// 分析API
export const analyticsAPI = {
  getDashboard: async () => {
    const response = await apiClient.get('/api/v1/analytics/dashboard')
    return response.data
  },
  
  getTrends: async () => {
    const response = await apiClient.get('/api/v1/analytics/conversations/trend')
    return response.data
  },
  
  getIntents: async () => {
    const response = await apiClient.get('/api/v1/analytics/intents/distribution')
    return response.data
  },
  
  getSatisfaction: async () => {
    const response = await apiClient.get('/api/v1/analytics/satisfaction/scores')
    return response.data
  },
  
  getPerformance: async () => {
    const response = await apiClient.get('/api/v1/analytics/performance/metrics')
    return response.data
  },
}

// 认证API
export const authAPI = {
  login: async (username: string, password: string) => {
    const response = await apiClient.post('/api/v1/auth/login', { username, password })
    return response.data
  },
  
  register: async (username: string, email: string, password: string) => {
    const response = await apiClient.post('/api/v1/auth/register', {
      username,
      email,
      password,
    })
    return response.data
  },
}

export default apiClient
