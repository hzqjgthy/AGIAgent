import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器：添加token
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

// 响应拦截器：处理错误
api.interceptors.response.use(
  (response) => response,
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
  login: (username: string, password: string) =>
    api.post('/auth/login', new URLSearchParams({ username, password }), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    }),
  register: (username: string, email: string, password: string) =>
    api.post('/auth/register', { username, email, password }),
  getCurrentUser: () => api.get('/auth/me'),
};

// 聊天API
export const chatAPI = {
  createConversation: (title?: string) =>
    api.post('/chat/conversations', { title }),
  getConversations: (skip = 0, limit = 20) =>
    api.get('/chat/conversations', { params: { skip, limit } }),
  getMessages: (conversationId: number) =>
    api.get(`/chat/conversations/${conversationId}/messages`),
  sendMessage: (conversationId: number, message: string, useRag = true, knowledgeBaseId?: number) =>
    api.post(`/chat/conversations/${conversationId}/message`, {
      message,
      use_rag: useRag,
      knowledge_base_id: knowledgeBaseId,
    }),
  submitFeedback: (conversationId: number, messageId: number, rating: number, comment?: string) =>
    api.post(`/chat/conversations/${conversationId}/feedback`, {
      message_id: messageId,
      rating,
      comment,
    }),
  deleteConversation: (conversationId: number) =>
    api.delete(`/chat/conversations/${conversationId}`),
};

// 知识库API
export const knowledgeAPI = {
  createKnowledgeBase: (name: string, description?: string, chunkSize = 1000, chunkOverlap = 200, enableGraph = true) =>
    api.post('/knowledge/bases', {
      name,
      description,
      chunk_size: chunkSize,
      chunk_overlap: chunkOverlap,
      enable_graph: enableGraph,
    }),
  getKnowledgeBases: (skip = 0, limit = 20) =>
    api.get('/knowledge/bases', { params: { skip, limit } }),
  getKnowledgeBase: (kbId: number) =>
    api.get(`/knowledge/bases/${kbId}`),
  deleteKnowledgeBase: (kbId: number) =>
    api.delete(`/knowledge/bases/${kbId}`),
  uploadDocument: (kbId: number, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/knowledge/bases/${kbId}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  getDocuments: (kbId: number, skip = 0, limit = 20) =>
    api.get(`/knowledge/bases/${kbId}/documents`, { params: { skip, limit } }),
  deleteDocument: (docId: number) =>
    api.delete(`/knowledge/documents/${docId}`),
  search: (kbId: number, query: string, k = 5) =>
    api.post(`/knowledge/bases/${kbId}/search`, { query, k }),
};

export default api;
