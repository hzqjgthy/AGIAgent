import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 聊天API
export const chatAPI = {
  sendMessage: async (message: string, conversationId?: number, useRag = true, useGraph = true) => {
    const response = await api.post('/chat/send', {
      message,
      conversation_id: conversationId,
      use_rag: useRag,
      use_graph: useGraph,
      collection_name: 'default',
    });
    return response.data;
  },

  getConversations: async () => {
    const response = await api.get('/chat/conversations');
    return response.data;
  },

  getMessages: async (conversationId: number) => {
    const response = await api.get(`/chat/conversations/${conversationId}/messages`);
    return response.data;
  },

  deleteConversation: async (conversationId: number) => {
    const response = await api.delete(`/chat/conversations/${conversationId}`);
    return response.data;
  },
};

// 文档API
export const documentAPI = {
  uploadDocument: async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  processDocument: async (documentId: number, createVectorStore = true, createGraph = true) => {
    const response = await api.post('/documents/process', {
      document_id: documentId,
      create_vector_store: createVectorStore,
      create_graph: createGraph,
      collection_name: 'default',
    });
    return response.data;
  },

  getDocuments: async (skip = 0, limit = 100) => {
    const response = await api.get('/documents/list', {
      params: { skip, limit },
    });
    return response.data;
  },

  deleteDocument: async (documentId: number) => {
    const response = await api.delete(`/documents/${documentId}`);
    return response.data;
  },

  getStats: async () => {
    const response = await api.get('/documents/stats');
    return response.data;
  },
};

export default api;