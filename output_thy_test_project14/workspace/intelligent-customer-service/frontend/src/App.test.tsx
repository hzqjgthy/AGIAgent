/**
 * 前端组件测试文件
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { ConfigProvider } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import App from './App'
import { useAuthStore } from './store/authStore'

// Mock authStore
vi.mock('./store/authStore', () => ({
  useAuthStore: vi.fn()
}))

const mockUseAuthStore = useAuthStore as unknown as {
  mockReturnValue: (value: any) => void
}

const renderWithProviders = (component: React.ReactElement) => {
  return render(
    <ConfigProvider locale={zhCN}>
      <BrowserRouter>{component}</BrowserRouter>
    </ConfigProvider>
  )
}

describe('App组件', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('未登录时应该显示登录页面', () => {
    mockUseAuthStore.mockReturnValue({
      isAuthenticated: false,
      user: null,
      token: null,
      login: vi.fn(),
      logout: vi.fn(),
      clearAuth: vi.fn()
    })

    renderWithProviders(<App />)
    
    expect(screen.getByText('登录')).toBeInTheDocument()
  })

  it('已登录时应该显示主页面', () => {
    mockUseAuthStore.mockReturnValue({
      isAuthenticated: true,
      user: { id: '1', username: 'test', email: 'test@example.com', full_name: 'Test User', is_active: true, created_at: '2024-01-01' },
      token: 'test-token',
      login: vi.fn(),
      logout: vi.fn(),
      clearAuth: vi.fn()
    })

    renderWithProviders(<App />)
    
    expect(screen.getByText('智能对话')).toBeInTheDocument()
  })
})