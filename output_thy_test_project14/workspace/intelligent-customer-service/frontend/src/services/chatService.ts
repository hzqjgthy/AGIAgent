import api from './api'
import type { ChatRequest, ChatResponse, Conversation, Message } from '@/types'

export const chatService = {
  // 发送消息并获取回复
  sendMessage: async (data: ChatRequest): Promise<ChatResponse> => {
    return api.post('/chat/message', data)
  },

  // 获取对话历史
  getConversations: async (params?: { skip?: number; limit?: number }) => {
    return api.get('/conversations', { params })
  },

  // 获取单个对话详情
  getConversation: async (conversationId: string) => {
    return api.get(`/conversations/${conversationId}`)
  },

  // 创建新对话
  createConversation: async (title?: string) => {
    return api.post('/conversations', { title })
  },

  // 更新对话标题
  updateConversation: async (conversationId: string, title: string) => {
    return api.put(`/conversations/${conversationId}`, { title })
  },

  // 删除对话
  deleteConversation: async (conversationId: string) => {
    return api.delete(`/conversations/${conversationId}`)
  },

  // 获取对话中的消息历史
  getMessages: async (conversationId: string) => {
    return api.get(`/chat/history?conversation_id=${conversationId}`)
  },

  // 提交反馈
  submitFeedback: async (messageId: string, feedback: { rating: number; comment?: string }) => {
    return api.post(`/chat/feedback`, { message_id: messageId, ...feedback })
  }
}