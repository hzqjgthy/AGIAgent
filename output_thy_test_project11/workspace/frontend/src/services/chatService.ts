import { useMutation, useQuery } from '@tanstack/react-query';
import apiClient from './api';
import { Conversation, Message } from '../store/chatStore';

interface SendMessageRequest {
  content: string;
  conversation_id?: number;
  use_hybrid_search?: boolean;
}

export const useGetConversations = () => {
  return useQuery({
    queryKey: ['conversations'],
    queryFn: () => apiClient.get('/chat/conversations'),
  });
};

export const useGetMessages = (conversationId?: number) => {
  return useQuery({
    queryKey: ['messages', conversationId],
    queryFn: () => apiClient.get(`/chat/conversations/${conversationId}/messages`),
    enabled: !!conversationId,
  });
};

export const useSendMessage = () => {
  return useMutation({
    mutationFn: (data: SendMessageRequest) => 
      apiClient.post('/chat/messages', data),
  });
};

export const useCreateConversation = () => {
  return useMutation({
    mutationFn: (data: { title?: string }) =>
      apiClient.post('/chat/conversations', data),
  });
};

export const useDeleteConversation = () => {
  return useMutation({
    mutationFn: (conversationId: number) =>
      apiClient.delete(`/chat/conversations/${conversationId}`),
  });
};