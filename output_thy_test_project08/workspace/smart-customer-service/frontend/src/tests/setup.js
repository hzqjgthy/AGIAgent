import '@testing-library/jest-dom'
import { vi } from 'vitest'

// 模拟环境变量
vi.mock('../services/chatApi', () => ({
  chatApi: {
    sendMessage: vi.fn(),
    getConversations: vi.fn(),
    getConversationMessages: vi.fn(),
    createConversation: vi.fn(),
    updateConversationStatus: vi.fn(),
    deleteConversation: vi.fn()
  }
}))

vi.mock('../services/knowledgeApi', () => ({
  knowledgeApi: {
    uploadDocument: vi.fn(),
    getDocuments: vi.fn(),
    deleteDocument: vi.fn(),
    getDocumentDetail: vi.fn(),
    getStats: vi.fn(),
    getGraphStats: vi.fn(),
    searchKnowledge: vi.fn()
  }
}))

// 模拟 localStorage
const localStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn()
}
global.localStorage = localStorageMock

// 模拟 window.matchMedia
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation(query => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
})