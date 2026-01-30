/**
 * API服务
 * 与后端通信的核心服务
 */
import axios from 'axios';
import { message } from 'antd';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

// 创建axios实例
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
apiClient.interceptors.request.use(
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
apiClient.interceptors.response.use(
  (response) => {
    return response.data;
  },
  (error) => {
    const errorMsg = error.response?.data?.detail || error.message || '请求失败';
    message.error(errorMsg);
    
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
    apiClient.post('/auth/login', { username, password }, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    }),
  
  register: (data: any) =>
    apiClient.post('/auth/register', data),
  
  getCurrentUser: () =>
    apiClient.get('/auth/me'),
};

// 问答API
export const qaAPI = {
  askQuestion: (data: any) =>
    apiClient.post('/qa/ask', data),
  
  getConversations: (params?: any) =>
    apiClient.get('/qa/conversations', { params }),
  
  getConversationMessages: (conversationId: number) =>
    apiClient.get(`/qa/conversations/${conversationId}/messages`),
  
  deleteConversation: (conversationId: number) =>
    apiClient.delete(`/qa/conversations/${conversationId}`),
  
  getStatistics: () =>
    apiClient.get('/qa/statistics'),
};

export default apiClient;
