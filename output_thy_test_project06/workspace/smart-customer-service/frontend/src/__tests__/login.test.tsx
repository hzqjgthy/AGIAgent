import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import LoginPage from '../app/login/page'
import { useRouter } from 'next/navigation'

// Mock next/router
jest.mock('next/navigation', () => ({
  useRouter() {
    return {
      push: jest.fn(),
      replace: jest.fn(),
      prefetch: jest.fn(),
    }
  },
}))

// Mock fetch
global.fetch = jest.fn()

describe('LoginPage', () => {
  const mockPush = jest.fn()

  beforeEach(() => {
    jest.clearAllMocks()
    ;(useRouter as jest.Mock).mockReturnValue({ push: mockPush })
  })

  it('renders login form by default', () => {
    render(<LoginPage />)
    expect(screen.getByText('登录')).toBeInTheDocument()
    expect(screen.getByPlaceholderText('username')).toBeInTheDocument()
    expect(screen.getByPlaceholderText('••••••••')).toBeInTheDocument()
  })

  it('switches to registration form', () => {
    render(<LoginPage />)
    
    const registerButton = screen.getByText('注册')
    fireEvent.click(registerButton)
    
    expect(screen.getByPlaceholderText('your@email.com')).toBeInTheDocument()
  })

  it('shows error message on failed login', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: false,
      json: async () => ({ detail: 'Invalid credentials' }),
    })

    render(<LoginPage />)

    const usernameInput = screen.getByPlaceholderText('username')
    const passwordInput = screen.getByPlaceholderText('••••••••')
    const submitButton = screen.getByRole('button', { name: /登录/ })

    fireEvent.change(usernameInput, { target: { value: 'testuser' } })
    fireEvent.change(passwordInput, { target: { value: 'wrongpass' } })
    fireEvent.click(submitButton)

    await waitFor(() => {
      expect(screen.getByText('Invalid credentials')).toBeInTheDocument()
    })
  })

  it('successful login redirects to home', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        access_token: 'test-token',
        user: { id: 1, username: 'testuser' },
      }),
    })

    render(<LoginPage />)

    const usernameInput = screen.getByPlaceholderText('username')
    const passwordInput = screen.getByPlaceholderText('••••••••')
    const submitButton = screen.getByRole('button', { name: /登录/ })

    fireEvent.change(usernameInput, { target: { value: 'testuser' } })
    fireEvent.change(passwordInput, { target: { value: 'password123' } })
    fireEvent.click(submitButton)

    await waitFor(() => {
      expect(localStorage.getItem('token')).toBe('test-token')
      expect(mockPush).toHaveBeenCalledWith('/')
    })
  })

  it('successful registration switches to login', async () => {
    ;(global.fetch as jest.Mock).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        id: 1,
        username: 'newuser',
        email: 'new@example.com',
      }),
    })

    render(<LoginPage />)

    // Switch to register
    fireEvent.click(screen.getByText('注册'))

    const emailInput = screen.getByPlaceholderText('your@email.com')
    const usernameInput = screen.getByPlaceholderText('username')
    const passwordInput = screen.getByPlaceholderText('••••••••')
    const submitButton = screen.getByRole('button', { name: /注册/ })

    fireEvent.change(emailInput, { target: { value: 'new@example.com' } })
    fireEvent.change(usernameInput, { target: { value: 'newuser' } })
    fireEvent.change(passwordInput, { target: { value: 'password123' } })
    fireEvent.click(submitButton)

    await waitFor(() => {
      expect(screen.getByText('登录')).toBeInTheDocument()
    })
  })

  it('handles network errors', async () => {
    ;(global.fetch as jest.Mock).mockRejectedValueOnce(new Error('Network error'))

    render(<LoginPage />)

    const submitButton = screen.getByRole('button', { name: /登录/ })
    fireEvent.click(submitButton)

    await waitFor(() => {
      expect(screen.getByText('网络错误，请检查连接')).toBeInTheDocument()
    })
  })

  it('validates required fields', async () => {
    render(<LoginPage />)

    const submitButton = screen.getByRole('button', { name: /登录/ })
    fireEvent.click(submitButton)

    // Form should not submit with empty fields
    expect(global.fetch).not.toHaveBeenCalled()
  })

  it('disables submit button while loading', async () => {
    ;(global.fetch as jest.Mock).mockImplementation(
      () => new Promise(resolve => setTimeout(resolve, 1000))
    )

    render(<LoginPage />)

    const usernameInput = screen.getByPlaceholderText('username')
    const passwordInput = screen.getByPlaceholderText('••••••••')
    const submitButton = screen.getByRole('button', { name: /登录/ })

    fireEvent.change(usernameInput, { target: { value: 'testuser' } })
    fireEvent.change(passwordInput, { target: { value: 'password' } })
    fireEvent.click(submitButton)

    await waitFor(() => {
      expect(submitButton).toBeDisabled()
    })
  })
})