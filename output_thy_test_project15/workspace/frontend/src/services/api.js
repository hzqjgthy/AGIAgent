import axios from 'axios';
import { message } from 'antd';

// 创建axios实例
const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器 - 添加token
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

// 响应拦截器 - 统一错误处理
api.interceptors.response.use(
  (response) => {
    return response.data;
  },
  (error) => {
    if (error.response) {
      const { status, data } = error.response;
      
      // 处理401未授权
      if (status === 401) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        window.location.href = '/login';
        message.error('登录已过期，请重新登录');
        return Promise.reject(error);
      }
      
      // 处理其他错误
      const errorMsg = data?.detail || data?.message || '请求失败';
      message.error(errorMsg);
    } else {
      message.error('网络连接失败');
    }
    return Promise.reject(error);
  }
);

// ========== 认证相关 ==========
export const authAPI = {
  // 用户注册
  register: (data) => api.post('/auth/register', data),
  
  // 用户登录
  login: (data) => {
    const formData = new FormData();
    formData.append('username', data.username);
    formData.append('password', data.password);
    return api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
  },
  
  // 获取当前用户信息
  getCurrentUser: () => api.get('/auth/me'),
};

// ========== 聊天相关 ==========
export const chatAPI = {
  // 发送消息
  sendMessage: (data) => api.post('/chat/chat', data),
  
  // 获取对话列表
  getConversations: (params) => api.get('/chat/conversations', { params }),
  
  // 获取对话详情
  getConversation: (id) => api.get(`/chat/conversations/${id}`),
  
  // 创建新对话
  createConversation: (data) => api.post('/chat/conversations', data || {}),
  
  // 删除对话
  deleteConversation: (id) => api.delete(`/chat/conversations/${id}`),
  
  // 获取对话历史消息
  getMessages: (conversationId, params) => 
    api.get(`/chat/conversations/${conversationId}/messages`, { params }),
};

// ========== 知识库相关 ==========
export const knowledgeAPI = {
  // 获取知识库列表
  getKnowledgeBases: (params) => api.get('/knowledge/knowledge-bases', { params }),
  
  // 获取知识库详情
  getKnowledgeBase: (id) => api.get(`/knowledge/knowledge-bases/${id}`),
  
  // 创建知识库
  createKnowledgeBase: (data) => api.post('/knowledge/knowledge-bases', data),
  
  // 更新知识库
  updateKnowledgeBase: (id, data) => api.put(`/knowledge/knowledge-bases/${id}`, data),
  
  // 删除知识库
  deleteKnowledgeBase: (id) => api.delete(`/knowledge/knowledge-bases/${id}`),
  
  // 上传文档
  uploadDocument: (kbId, file, onProgress) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post(`/knowledge/knowledge-bases/${kbId}/documents`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress) {
          const percentCompleted = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total
          );
          onProgress(percentCompleted);
        }
      },
    });
  },
  
  // 获取知识库文档列表
  getDocuments: (kbId, params) => 
    api.get(`/knowledge/knowledge-bases/${kbId}/documents`, { params }),
  
  // 删除文档
  deleteDocument: (kbId, docId) => 
    api.delete(`/knowledge/knowledge-bases/${kbId}/documents/${docId}`),
  
  // 搜索文档
  searchDocuments: (data) => api.post('/knowledge/search', data),
};

// ========== 知识图谱相关 ==========
export const graphAPI = {
  // 图谱搜索
  searchGraph: (data) => api.post('/graph/search', data),
  
  // 获取图谱统计
  getStatistics: () => api.get('/graph/statistics'),
  
  // 获取实体详情
  getEntityDetails: (entityName) => 
    api.get(`/graph/entities/${encodeURIComponent(entityName)}`),
};

// ========== 管理员相关 ==========
export const adminAPI = {
  // 获取系统统计
  getStatistics: () => api.get('/admin/statistics'),
  
  // 获取用户列表
  getUsers: (params) => api.get('/admin/users', { params }),
  
  // 禁用/启用用户
  toggleUser: (userId) => api.put(`/admin/users/${userId}/toggle`),
  
  // 获取所有对话
  getAllConversations: (params) => 
    api.get('/admin/conversations', { params }),
  
  // 删除对话
  deleteConversation: (id) => api.delete(`/admin/conversations/${id}`),
  
  // 获取系统日志
  getLogs: (params) => api.get('/admin/logs', { params }),
};

export default api;