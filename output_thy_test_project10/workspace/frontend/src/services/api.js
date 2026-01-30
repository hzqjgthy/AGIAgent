import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || '/api/v1';

// 创建axios实例
const api = axios.create({
  baseURL: API_BASE_URL,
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
  (response) => response.data,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// 认证API
export const authAPI = {
  login: (username, password) => {
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);
    return api.post('/auth/login', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },
  
  register: (userData) => api.post('/auth/register', userData),
  
  getCurrentUser: () => api.get('/auth/me'),
  
  updateProfile: (data) => api.put('/auth/me', data),
};

// 聊天API
export const chatAPI = {
  sendMessage: (data) => api.post('/chat/chat', data),
  
  getConversations: (params) => api.get('/chat/conversations', { params }),
  
  getConversation: (conversationId) => api.get(`/chat/conversations/${conversationId}`),
  
  getMessages: (conversationId) => api.get(`/chat/conversations/${conversationId}/messages`),
  
  deleteConversation: (conversationId) => api.delete(`/chat/conversations/${conversationId}`),
};

// 文档API
export const documentAPI = {
  uploadDocument: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },
  
  getDocuments: (params) => api.get('/documents/documents', { params }),
  
  getDocument: (documentId) => api.get(`/documents/documents/${documentId}`),
  
  deleteDocument: (documentId) => api.delete(`/documents/documents/${documentId}`),
  
  reprocessDocument: (documentId) => api.post(`/documents/documents/${documentId}/reprocess`),
};

// 系统API
export const systemAPI = {
  getHealth: () => api.get('/health', { baseURL: '' }),
  
  getStats: () => api.get('/stats'),
};

export default api;