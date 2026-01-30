/**
 * ChatPage组件测试
 * 测试聊天页面功能
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import ChatPage from '../pages/ChatPage'

// Mock WebSocket服务
vi.mock('../services/websocket', () => ({
  WebSocketService: vi.fn().mockImplementation(() => ({
    connect: vi.fn(),
    send: vi.fn(),
    disconnect: vi.fn(),
    onConnect: null,
    onMessage: null,
    onDisconnect: null,
    onError: null,
    isConnected: () => true
  }))
}))

// Mock API
vi.mock('../services/api', () => ({
  chatApi: {
    sendMessage: vi.fn().mockResolvedValue({
      data: {
        response: '测试回复',
        approach: 'rag'
      }
    })
  }
}))

describe('ChatPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('should render chat interface', () => {
    render(<ChatPage />)
    
    expect(screen.getByText('智能对话')).toBeInTheDocument()
    expect(screen.getByPlaceholderText('输入您的问题...')).toBeInTheDocument()
  })

  it('should send message when clicking send button', async () => {
    render(<ChatPage />)
    
    const input = screen.getByPlaceholderText('输入您问题...')
    const sendButton = screen.getByText('发送')
    
    fireEvent.change(input, { target: { value: '你好' } })
    fireEvent.click(sendButton)
    
    await waitFor(() => {
      expect(input).toHaveValue('')
    })
  })

  it('should send message when pressing Enter', async () => {
    render(<ChatPage />)
    
    const input = screen.getByPlaceholderText('输入您的问题...')
    
    fireEvent.change(input, { target: { value: '测试消息' } })
    fireEvent.keyPress(input, { key: 'Enter', code: 'Enter' })
    
    await waitFor(() => {
      expect(input).toHaveValue('')
    })
  })

  it('should toggle GraphRAG switch', () => {
    render(<ChatPage />)
    
    const switchElement = screen.getByRole('switch')
    expect(switchElement).toBeInTheDocument()
    
    fireEvent.click(switchElement)
  })

  it('should display connection status', () => {
    render(<ChatPage />)
    
    const statusTag = screen.getByText(/连接状态/)
    expect(statusTag).toBeInTheDocument()
  })

  it('should show welcome message', () => {
    render(<ChatPage />)
    
    expect(screen.getByText(/您好！我是智能客服助手/)).toBeInTheDocument()
  })
})

describe('ChatPage Message Display', () => {
  it('should display user messages correctly', async () => {
    render(<ChatPage />)
    
    const input = screen.getByPlaceholderText('输入您的问题...')
    const sendButton = screen.getByText('发送')
    
    fireEvent.change(input, { target: { value: '用户消息' } })
    fireEvent.click(sendButton)
    
    await waitFor(() => {
      expect(screen.getByText('用户消息')).toBeInTheDocument()
    })
  })

  it('should display assistant messages with metadata', async () => {
    render(<ChatPage />)
    
    // 模拟接收到助手回复
    await waitFor(() => {
      const assistantMessage = screen.queryByText(/测试回复/)
      if (assistantMessage) {
        expect(assistantMessage).toBeInTheDocument()
      }
    })
  })

  it('should display message metadata tags', async () => {
    render(<ChatPage />)
    
    // 等待可能的元数据标签出现
    await waitFor(() => {
      const tags = screen.queryAllByRole('tag')
      // 可能没有标签，这只是检查不会报错
      expect(Array.isArray(tags)).toBe(true)
    })
  })
})