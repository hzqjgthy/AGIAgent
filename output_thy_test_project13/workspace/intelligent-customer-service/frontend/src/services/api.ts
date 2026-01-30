import axios from 'axios';

// 创建axios实例
const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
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
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        try {
          const response = await axios.post('/api/auth/refresh', {
            refresh_token: refreshToken,
          });
          const { access_token } = response.data;
          localStorage.setItem('access_token', access_token);
          originalRequest.headers.Authorization = `Bearer ${access_token}`;
          return api(originalRequest);
        } catch (err) {
          localStorage.clear();
          window.location.href = '/login';
        }
      } else {
        window.location.href = '/login';
      }
    }
    
    return Promise.reject(error);
  }
);

// API接口定义
export const authAPI = {
  login: (username: string, password: string) =>
    api.post('/auth/login', { username, password }),
  register: (data: any) =>
    api.post('/auth/register', data),
  getCurrentUser: () =>
    api.get('/auth/me'),
  logout: () =>
    api.post('/auth/logout'),
};

export const knowledgeAPI = {
  getList: (params?: any) =>
    api.get('/knowledge-bases/', { params }),
  create: (data: any) =>
    api.post('/knowledge-bases/', data),
  update: (id: string, data: any) =>
    api.put(`/knowledge-bases/${id}`, data),
  delete: (id: string) =>
    api.delete(`/knowledge-bases/${id}`),
  getDetail: (id: string) =>
    api.get(`/knowledge-bases/${id}`),
};

export const documentAPI = {
  upload: (kbId: string, file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('kb_id', kbId);
    return api.post('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  getList: (params?: any) =>
    api.get('/documents/', { params }),
  delete: (id: string) =>
    api.delete(`/documents/${id}`),
  getChunks: (id: string) =>
    api.get(`/documents/${id}/chunks`),
};

export const conversationAPI = {
  getList: (params?: any) =>
    api.get('/conversations/', { params }),
  create: (data: any) =>
    api.post('/conversations/', data),
  getDetail: (id: string) =>
    api.get(`/conversations/${id}`),
  chat: (data: any) =>
    api.post('/conversations/chat', data),
  delete: (id: string) =>
    api.delete(`/conversations/${id}`),
};

export const ragAPI = {
  query: (data: any) =>
    api.post('/rag/query', data),
  graphQuery: (data: any) =>
    api.post('/rag/graph/query', data),
  search: (data: any) =>
    api.post('/rag/search', data),
};

export const ticketAPI = {
  getList: (params?: any) =>
    api.get('/tickets/', { params }),
  create: (data: any) =>
    api.post('/tickets/', data),
  update: (id: string, data: any) =>
    api.put(`/tickets/${id}`, data),
  assign: (id: string, userId: string) =>
    api.post(`/tickets/${id}/assign`, { user_id: userId }),
  addFeedback: (id: string, data: any) =>
    api.post(`/tickets/${id}/feedback`, data),
};

export const analyticsAPI = {
  getDashboard: () =>
    api.get('/analytics/dashboard'),
  getConversationStats: (params?: any) =>
    api.get('/analytics/conversations', { params }),
  getTicketStats: (params?: any) =>
    api.get('/analytics/tickets', { params }),
};

export default api;
