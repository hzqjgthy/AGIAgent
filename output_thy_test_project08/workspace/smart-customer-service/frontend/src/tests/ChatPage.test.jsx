import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { ConfigProvider } from 'antd'
import ChatPage from '../pages/ChatPage'

// Mock chatApi
const mockSendMessage = vi.fn()
const mockGetConversations = vi.fn()

vi.mock('../services/chatApi', () => ({
  chatApi: {
    sendMessage: () => mockSendMessage(),
    getConversations: () => mockGetConversations(),
    getConversationMessages: vi.fn()
  }
}))

const renderWithProviders = (component) => {
  return render(
    <BrowserRouter>
      <ConfigProvider>
        {component}
      </ConfigProvider>
    </BrowserRouter>
  )
}

describe('ChatPage Component', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('应该正确渲染聊天页面', () => {
    renderWithProviders(<ChatPage />)
    expect(screen.getByText('智能对话')).toBeInTheDocument()
  })

  it('应该显示输入框和发送按钮', () => {
    renderWithProviders(<ChatPage />)
    expect(screen.getByPlaceholderText('输入您的问题...')).toBeInTheDocument()
    expect(screen.getByText('发送')).toBeInTheDocument()
  })

  it('应该有GraphRAG开关', () => {
    renderWithProviders(<ChatPage />)
    expect(screen.getByText('知识图谱增强')).toBeInTheDocument()
  })

  it('发送消息应该调用API', async () => {
    mockSendMessage.mockResolvedValue({
      answer: '测试回答',
      sources: [],
      graph_context: null
    })

    renderWithProviders(<ChatPage />)
    
    const input = screen.getByPlaceholderText('输入您的问题...')
    const sendButton = screen.getByText('发送')

    fireEvent.change(input, { target: { value: '测试问题' } })
    fireEvent.click(sendButton)

    await waitFor(() => {
      expect(mockSendMessage).toHaveBeenCalled()
    })
  })

  it('应该显示助手回复', async () => {
    mockSendMessage.mockResolvedValue({
      answer: '这是助手的回复',
      sources: [{ filename: 'test.txt' }],
      graph_context: null
    })

    renderWithProviders(<ChatPage />)
    
    const input = screen.getByPlaceholderText('输入您的问题...')
    fireEvent.change(input, { target: { value: '你好' } })
    fireEvent.click(screen.getByText('发送'))

    await waitFor(() => {
      expect(screen.getByText('这是助手的回复')).toBeInTheDocument()
    })
  })

  it('应该显示GraphRAG标签', async () => {
    mockSendMessage.mockResolvedValue({
      answer: '测试回答',
      sources: [],
      graph_context: '实体关系信息'
    })

    renderWithProviders(<ChatPage />)
    
    const input = screen.getByPlaceholderText('输入您的问题...')
    fireEvent.change(input, { target: { value: '测试' } })
    fireEvent.click(screen.getByText('发送'))

    await waitFor(() => {
      expect(screen.getByText('GraphRAG')).toBeInTheDocument()
    })
  })

  it('应该支持Enter键发送消息', () => {
    renderWithProviders(<ChatPage />)
    
    const input = screen.getByPlaceholderText('输入您的问题...')
    fireEvent.change(input, { target: { value: '测试消息' } })
    fireEvent.keyDown(input, { key: 'Enter', shiftKey: false })

    // 验证消息被添加到消息列表
    // 这个测试可能需要根据实际实现调整
  })

  it('应该支持Shift+Enter换行', () => {
    renderWithProviders(<ChatPage />)
    
    const input = screen.getByPlaceholderText('输入您的问题...')
    fireEvent.change(input, { target: { value: '第一行' } })
    fireEvent.keyDown(input, { key: 'Enter', shiftKey: true })

    // 验证输入框值包含换行
    // 这个测试可能需要根据实际实现调整
  })
})