import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'

const api = axios.create({
  baseURL: API_BASE_URL,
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
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// 认证API
export const authAPI = {
  register: (data: { username: string; email: string; password: string; full_name?: string }) =>
    api.post('/auth/register', data),
  login: (username: string, password: string) => {
    const formData = new FormData()
    formData.append('username', username)
    formData.append('password', password)
    return api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  getCurrentUser: () => api.get('/auth/me'),
  updateCurrentUser: (data: { email?: string; full_name?: string; password?: string }) =>
    api.put('/auth/me', data),
}

// 对话API
export const conversationAPI = {
  create: (title?: string) => api.post('/conversations', { title }),
  list: (limit: number = 20) => api.get('/conversations', { params: { limit } }),
  get: (id: number) => api.get(`/conversations/${id}`),
  sendMessage: (id: number, content: string, useRag: boolean = true, useGraphrag: boolean = true) =>
    api.post(`/conversations/${id}/messages`, { content, use_rag: useRag, use_graphrag: useGraphrag }),
  delete: (id: number) => api.delete(`/conversations/${id}`),
  updateTitle: (id: number, title: string) => api.put(`/conversations/${id}/title`, null, { params: { title } }),
}

// 知识库API
export const knowledgeAPI = {
  upload: (file: File, title?: string) => {
    const formData = new FormData()
    formData.append('file', file)
    if (title) formData.append('title', title)
    return api.post('/knowledge/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  list: (skip: number = 0, limit: number = 50) =>
    api.get('/knowledge/documents', { params: { skip, limit } }),
  delete: (id: number) => api.delete(`/knowledge/documents/${id}`),
  getStats: () => api.get('/knowledge/stats'),
  clear: () => api.post('/knowledge/clear'),
}

export default api