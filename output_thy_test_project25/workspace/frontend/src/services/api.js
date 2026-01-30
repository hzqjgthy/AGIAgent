import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 聊天服务
export const chatService = {
  sendMessage: async (data) => {
    const response = await api.post('/api/chat/message', data)
    return response.data
  },
  
  getSessions: async () => {
    const response = await api.get('/api/chat/sessions')
    return response.data
  },
  
  getSessionMessages: async (sessionId) => {
    const response = await api.get(`/api/chat/sessions/${sessionId}/messages`)
    return response.data
  },
  
  deleteSession: async (sessionId) => {
    const response = await api.delete(`/api/chat/sessions/${sessionId}`)
    return response.data
  }
}

// 文档服务
export const documentService = {
  uploadDocument: async (formData) => {
    const response = await api.post('/api/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
    return response.data
  },
  
  getDocuments: async () => {
    const response = await api.get('/api/documents/')
    return response.data
  },
  
  getDocument: async (docId) => {
    const response = await api.get(`/api/documents/${docId}`)
    return response.data
  },
  
  deleteDocument: async (docId) => {
    const response = await api.delete(`/api/documents/${docId}`)
    return response.data
  }
}

// 知识图谱服务
export const graphService = {
  getEntities: async (limit = 50) => {
    const response = await api.get(`/api/graph/entities?limit=${limit}`)
    return response.data
  },
  
  getRelatedEntities: async (entityName, maxDepth = 2) => {
    const response = await api.get(
      `/api/graph/entities/${entityName}/related?max_depth=${maxDepth}`
    )
    return response.data
  },
  
  getGraphData: async (limit = 100) => {
    const response = await api.get(`/api/graph/graph?limit=${limit}`)
    return response.data
  },
  
  searchGraph: async (query) => {
    const response = await api.get(`/api/graph/search?query=${encodeURIComponent(query)}`)
    return response.data
  },
  
  getGraphStats: async () => {
    const response = await api.get('/api/graph/stats')
    return response.data
  }
}

// 健康检查
export const healthService = {
  check: async () => {
    const response = await api.get('/api/health/')
    return response.data
  },
  
  checkDatabase: async () => {
    const response = await api.get('/api/health/db')
    return response.data
  }
}

export default api