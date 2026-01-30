import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface Message {
  id?: number;
  role: 'user' | 'assistant' | 'system';
  content: string;
  created_at: Date | string;
  metadata?: any;
}

export interface Conversation {
  id: number;
  title: string;
  status: string;
  created_at: Date | string;
  updated_at: Date | string;
}

interface ChatState {
  currentConversation: Conversation | null;
  conversations: Conversation[];
  messages: Message[];
  setCurrentConversation: (conv: Conversation | null) => void;
  setConversations: (convs: Conversation[]) => void;
  addMessage: (message: Message) => void;
  clearMessages: () => void;
}

export const useChatStore = create<ChatState>()(
  persist(
    (set) => ({
      currentConversation: null,
      conversations: [],
      messages: [],
      
      setCurrentConversation: (conv) => 
        set({ currentConversation: conv, messages: [] }),
      
      setConversations: (convs) => 
        set({ conversations: convs }),
      
      addMessage: (message) =>
        set((state) => ({
          messages: [...state.messages, message]
        })),
      
      clearMessages: () => 
        set({ messages: [] }),
    }),
    {
      name: 'chat-storage',
    }
  )
);