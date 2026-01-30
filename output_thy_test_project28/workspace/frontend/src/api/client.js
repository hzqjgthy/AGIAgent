import axios from 'axios';
import { message } from 'antd';

// 创建axios实例
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    if (error.response) {
      switch (error.response.status) {
        case 401:
          localStorage.removeItem('token');
          window.location.href = '/login';
          message.error('登录已过期，请重新登录');
          break;
        case 403:
          message.error('没有权限访问此资源');
          break;
        case 404:
          message.error('请求的资源不存在');
          break;
        case 500:
          message.error('服务器错误，请稍后重试');
          break;
        default:
          message.error(error.response.data?.detail || '请求失败');
      }
    } else if (error.request) {
      message.error('网络错误，请检查您的连接');
    } else {
      message.error('请求配置错误');
    }
    return Promise.reject(error);
  }
);

// 认证API
export const authAPI = {
  login: (credentials) => api.post('/auth/login', credentials),
  register: (userData) => api.post('/auth/register', userData),
  getProfile: () => api.get('/auth/me'),
};

// 聊天API
export const chatAPI = {
  getSessions: () => api.get('/chat/sessions'),
  getSession: (sessionId) => api.get(`/chat/sessions/${sessionId}`),
  createSession: (title) => api.post('/chat/sessions', { title }),
  deleteSession: (sessionId) => api.delete(`/chat/sessions/${sessionId}`),
  getMessages: (sessionId) => api.get(`/chat/sessions/${sessionId}/messages`),
  sendMessage: (sessionId, content, options = {}) => 
    api.post(`/chat/sessions/${sessionId}/messages`, { content, ...options }),
  streamMessage: (sessionId, content, options = {}) => 
    api.post(`/chat/sessions/${sessionId}/stream`, { content, ...options }, {
      responseType: 'stream',
    }),
};

// 知识库API
export const knowledgeAPI = {
  getDocuments: (params) => api.get('/knowledge/documents', { params }),
  getDocument: (docId) => api.get(`/knowledge/documents/${docId}`),
  uploadDocument: (formData) => api.post('/knowledge/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  updateDocument: (docId, data) => api.put(`/knowledge/documents/${docId}`, data),
  deleteDocument: (docId) => api.delete(`/knowledge/documents/${docId}`),
  reindexDocument: (docId) => api.post(`/knowledge/documents/${docId}/reindex`),
  getCategories: () => api.get('/knowledge/categories'),
};

// 用户管理API
export const userAPI = {
  getUsers: (params) => api.get('/users', { params }),
  getUser: (userId) => api.get(`/users/${userId}`),
  updateUser: (userId, data) => api.put(`/users/${userId}`, data),
  deleteUser: (userId) => api.delete(`/users/${userId}`),
  updateProfile: (data) => api.put('/users/profile', data),
};

// 分析API
export const analyticsAPI = {
  getOverview: () => api.get('/analytics/overview'),
  getChatStats: (params) => api.get('/analytics/chats', { params }),
  getUserStats: (params) => api.get('/analytics/users', { params }),
  getKnowledgeStats: (params) => api.get('/analytics/knowledge', { params }),
};

// RAG API
export const ragAPI = {
  search: (query, options = {}) => api.post('/rag/search', { query, ...options }),
  upload: (formData) => api.post('/rag/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  getStatus: () => api.get('/rag/status'),
};

// GraphRAG API
export const graphAPI = {
  query: (query, options = {}) => api.post('/graph/query', { query, ...options }),
  getEntities: (params) => api.get('/graph/entities', { params }),
  getRelationships: (params) => api.get('/graph/relationships', { params }),
  findPath: (start, end, options = {}) => api.post('/graph/path', { start, end, ...options }),
  getGraphStats: () => api.get('/graph/stats'),
};

export default api;