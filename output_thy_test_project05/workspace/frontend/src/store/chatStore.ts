import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: number
  metadata?: {
    rag_used?: boolean
    graphrag_used?: boolean
    sources?: string[]
    confidence?: number
    intent?: string
  }
}

interface ChatState {
  messages: Message[]
  isLoading: boolean
  error: string | null
  useRAG: boolean
  useGraphRAG: boolean
  currentSessionId: string
  
  // Actions
  addMessage: (message: Omit<Message, 'id' | 'timestamp'>) => void
  updateLastMessage: (content: string, metadata?: any) => void
  setLoading: (loading: boolean) => void
  setError: (error: string | null) => void
  toggleRAG: () => void
  toggleGraphRAG: () => void
  clearMessages: () => void
  setSessionId: (sessionId: string) => void
}

export const useChatStore = create<ChatState>()(
  persist(
    (set, get) => ({
      messages: [],
      isLoading: false,
      error: null,
      useRAG: true,
      useGraphRAG: true,
      currentSessionId: '',
      
      addMessage: (message) => {
        const newMessage: Message = {
          ...message,
          id: Date.now().toString() + Math.random().toString(36).substr(2, 9),
          timestamp: Date.now(),
        }
        set((state) => ({
          messages: [...state.messages, newMessage],
        }))
      },
      
      updateLastMessage: (content, metadata) => {
        set((state) => {
          const messages = [...state.messages]
          const lastMessage = messages[messages.length - 1]
          if (lastMessage && lastMessage.role === 'assistant') {
            messages[messages.length - 1] = {
              ...lastMessage,
              content,
              metadata: { ...lastMessage.metadata, ...metadata },
            }
          }
          return { messages }
        })
      },
      
      setLoading: (loading) => set({ isLoading: loading }),
      
      setError: (error) => set({ error }),
      
      toggleRAG: () => set((state) => ({ useRAG: !state.useRAG })),
      
      toggleGraphRAG: () => set((state) => ({ useGraphRAG: !state.useGraphRAG })),
      
      clearMessages: () => set({ messages: [] }),
      
      setSessionId: (sessionId) => set({ currentSessionId: sessionId }),
    }),
    {
      name: 'chat-storage',
      partialize: (state) => ({
        messages: state.messages,
        useRAG: state.useRAG,
        useGraphRAG: state.useGraphRAG,
      }),
    }
  )
)
