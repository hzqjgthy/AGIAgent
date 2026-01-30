import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000, // 知识库上传需要更长超时时间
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

export const knowledgeApi = {
  // 上传文档
  uploadDocument: async (file, metadata) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('title', metadata.title)
    formData.append('description', metadata.description || '')
    formData.append('category', metadata.category || '')

    return await apiClient.post('/api/knowledge/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 获取文档列表
  getDocuments: async (page = 1, pageSize = 10) => {
    return await apiClient.get('/api/knowledge/documents', {
      params: { page, page_size: pageSize }
    })
  },

  // 删除文档
  deleteDocument: async (documentId) => {
    return await apiClient.delete(`/api/knowledge/documents/${documentId}`)
  },

  // 获取文档详情
  getDocumentDetail: async (documentId) => {
    return await apiClient.get(`/api/knowledge/documents/${documentId}`)
  },

  // 获取统计信息
  getStats: async () => {
    return await apiClient.get('/api/knowledge/stats')
  },

  // 获取图谱统计
  getGraphStats: async () => {
    return await apiClient.get('/api/knowledge/graph/stats')
  },

  // 搜索知识
  searchKnowledge: async (query, topK = 5) => {
    return await apiClient.get('/api/knowledge/search', {
      params: { query, top_k: topK }
    })
  },

  // 获取图谱实体
  getGraphEntities: async (limit = 20) => {
    return await apiClient.get('/api/knowledge/graph/entities', {
      params: { limit }
    })
  },

  // 获取实体关系
  getEntityRelations: async (entityId) => {
    return await apiClient.get(`/api/knowledge/graph/entities/${entityId}/relations`)
  },

  // 重新索引文档
  reindexDocument: async (documentId) => {
    return await apiClient.post(`/api/knowledge/documents/${documentId}/reindex`)
  }
}