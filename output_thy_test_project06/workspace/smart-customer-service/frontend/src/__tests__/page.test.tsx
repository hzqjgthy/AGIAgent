import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import HomePage from '../app/page'

// Mock fetch
global.fetch = jest.fn()

describe('HomePage', () => {
  beforeEach(() => {
    jest.clearAllMocks()
    localStorage.clear()
  })

  it('renders login prompt when not authenticated', () => {
    render(<HomePage />)
    expect(screen.getByText('请先登录')).toBeInTheDocument()
  })

  it('renders chat interface when authenticated', async () => {
    localStorage.setItem('token', 'test-token')
    localStorage.setItem('user', JSON.stringify({ id: 1, username: 'test' }))

    ;(global.fetch as jest.Mock).mockResolvedValueOnce({
      json: async () => ({ conversations: [] }),
    })

    render(<HomePage />)
    
    await waitFor(() => {
      expect(screen.getByPlaceholderText('输入您的问题...')).toBeInTheDocument()
    })
  })

  it('sends message when form is submitted', async () => {
    localStorage.setItem('token', 'test-token')
    localStorage.setItem('user', JSON.stringify({ id: 1, username: 'test' }))

    ;(global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        json: async () => ({ conversations: [] }),
      })
      .mockResolvedValueOnce({
        json: async () => ({
          answer: 'Test answer',
          sources: [],
          conversation_id: '1',
        }),
      })

    render(<HomePage />)

    await waitFor(() => {
      expect(screen.getByPlaceholderText('输入您的问题...')).toBeInTheDocument()
    })

    const input = screen.getByPlaceholderText('输入您的问题...')
    const button = screen.getByRole('button')

    fireEvent.change(input, { target: { value: 'Test question' } })
    fireEvent.click(button)

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/chat/completions'),
        expect.objectContaining({
          method: 'POST',
          body: expect.stringContaining('Test question'),
        })
      )
    })
  })

  it('toggles graph enhancement', async () => {
    localStorage.setItem('token', 'test-token')
    localStorage.setItem('user', JSON.stringify({ id: 1, username: 'test' }))

    ;(global.fetch as jest.Mock).mockResolvedValue({
      json: async () => ({ conversations: [] }),
    })

    render(<HomePage />)

    await waitFor(() => {
      expect(screen.getByText('知识图谱增强')).toBeInTheDocument()
    })

    const toggle = screen.getByRole('checkbox')
    fireEvent.click(toggle)

    expect(toggle).toBeChecked()
  })

  it('displays error message on failed request', async () => {
    localStorage.setItem('token', 'test-token')
    localStorage.setItem('user', JSON.stringify({ id: 1, username: 'test' }))

    ;(global.fetch as jest.Mock)
      .mockResolvedValueOnce({
        json: async () => ({ conversations: [] }),
      })
      .mockRejectedValueOnce(new Error('Network error'))

    render(<HomePage />)

    await waitFor(() => {
      expect(screen.getByPlaceholderText('输入您的问题...')).toBeInTheDocument()
    })

    const input = screen.getByPlaceholderText('输入您的问题...')
    const button = screen.getByRole('button')

    fireEvent.change(input, { target: { value: 'Test' } })
    fireEvent.click(button)

    await waitFor(() => {
      expect(screen.getByText(/发送失败/)).toBeInTheDocument()
    })
  })
})