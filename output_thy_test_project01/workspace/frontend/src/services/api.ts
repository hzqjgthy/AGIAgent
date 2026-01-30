import axios from 'axios'
import { useAuthStore } from '../stores/authStore'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    const token = useAuthStore.getState().token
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
      useAuthStore.getState().logout()
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// 认证API
export const authAPI = {
  login: (username: string, password: string) =>
    api.post('/auth/login', { username, password }),
  register: (username: string, email: string, password: string) =>
    api.post('/auth/register', { username, email, password }),
  getProfile: () => api.get('/auth/profile'),
}

// 知识库API
export const knowledgeBaseAPI = {
  list: () => api.get('/knowledge-bases/'),
  create: (data: { name: string; description?: string }) =>
    api.post('/knowledge-bases/', data),
  get: (id: number) => api.get(`/knowledge-bases/${id}`),
  delete: (id: number) => api.delete(`/knowledge-bases/${id}`),
  getStats: (id: number) => api.get(`/knowledge-bases/${id}/stats`),
}

// 文档API
export const documentAPI = {
  upload: (knowledgeBaseId: number, file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/knowledge-bases/${knowledgeBaseId}/documents`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
  },
  list: (knowledgeBaseId: number) =>
    api.get(`/knowledge-bases/${knowledgeBaseId}/documents`),
  delete: (knowledgeBaseId: number, documentId: number) =>
    api.delete(`/knowledge-bases/${knowledgeBaseId}/documents/${documentId}`),
}

// 对话API
export const conversationAPI = {
  list: () => api.get('/conversations/'),
  create: (data: { title?: string; knowledge_base_id?: number }) =>
    api.post('/conversations/', data),
  get: (id: number) => api.get(`/conversations/${id}`),
  getMessages: (id: number) => api.get(`/conversations/${id}/messages`),
  delete: (id: number) => api.delete(`/conversations/${id}`),
}

// 聊天API
export const chatAPI = {
  sendMessage: (data: {
    conversation_id?: number
    message: string
    knowledge_base_id?: number
    use_rag?: boolean
    use_graph?: boolean
    stream?: boolean
  }) => api.post('/chat/message', data),
}

export default api