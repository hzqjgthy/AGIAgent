import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';

// API基础配置
const BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

// 创建axios实例
const apiClient: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    // 从localStorage获取token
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
apiClient.interceptors.response.use(
  (response: AxiosResponse) => {
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      // 未授权，清除token并跳转登录
      localStorage.removeItem('access_token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// API接口定义
export const authAPI = {
  // 用户登录
  login: (username: string, password: string) => {
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);
    
    return apiClient.post('/auth/login', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  // 用户注册
  register: (data: { username: string; email: string; password: string; full_name?: string }) => {
    return apiClient.post('/auth/register', data);
  },

  // 用户登出
  logout: () => {
    return apiClient.post('/auth/logout');
  },
};

export const chatAPI = {
  // 发送消息
  sendMessage: (data: {
    message: string;
    conversation_id?: number;
    use_rag?: boolean;
    use_graphrag?: boolean;
  }) => {
    return apiClient.post('/chat/query', data);
  },

  // 获取对话列表
  getConversations: (params?: { skip?: number; limit?: number }) => {
    return apiClient.get('/chat/conversations', { params });
  },

  // 获取对话详情
  getConversation: (conversationId: number) => {
    return apiClient.get(`/chat/conversations/${conversationId}`);
  },

  // 获取对话消息
  getMessages: (conversationId: number, params?: { skip?: number; limit?: number }) => {
    return apiClient.get(`/chat/conversations/${conversationId}/messages`, { params });
  },

  // 删除对话
  deleteConversation: (conversationId: number) => {
    return apiClient.delete(`/chat/conversations/${conversationId}`);
  },
};

export const documentAPI = {
  // 上传文档
  uploadDocument: (file: File, useGraphRag: boolean = false) => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('use_graphrag', useGraphRag.toString());
    
    return apiClient.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  // 获取文档列表
  getDocuments: (params?: { skip?: number; limit?: number }) => {
    return apiClient.get('/documents', { params });
  },

  // 获取文档详情
  getDocument: (documentId: number) => {
    return apiClient.get(`/documents/${documentId}`);
  },

  // 删除文档
  deleteDocument: (documentId: number) => {
    return apiClient.delete(`/documents/${documentId}`);
  },

  // 重新处理文档
  reprocessDocument: (documentId: number, useGraphRag: boolean = false) => {
    return apiClient.post(`/documents/reprocess/${documentId}`, null, {
      params: { use_graphrag: useGraphRag },
    });
  },
};

export default apiClient;