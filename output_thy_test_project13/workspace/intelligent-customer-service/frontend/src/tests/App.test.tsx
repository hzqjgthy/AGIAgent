/**
 * 智能客服系统 - 应用组件测试
 */

import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import App from '../App';

// Mock API服务
vi.mock('../services/api', () => ({
  authAPI: {
    login: vi.fn(() => Promise.resolve({ data: { access_token: 'test_token', user: { id: '1', username: 'admin' } } })),
    logout: vi.fn(() => Promise.resolve()),
  },
  knowledgeAPI: {
    list: vi.fn(() => Promise.resolve({ data: [] })),
  },
}));

// Mock Auth Store
vi.mock('../store/authStore', () => ({
  useAuthStore: vi.fn(() => ({
    user: null,
    token: null,
    isAuthenticated: false,
    setAuth: vi.fn(),
    logout: vi.fn(),
  })),
}));

const Wrapper = ({ children }: { children: React.ReactNode }) => {
  return (
    <BrowserRouter>
      <ConfigProvider locale={zhCN}>
        {children}
      </ConfigProvider>
    </BrowserRouter>
  );
};

describe('App组件测试', () => {
  it('应该正确渲染应用', () => {
    render(
      <Wrapper>
        <App />
      </Wrapper>
    );
    expect(document.querySelector('.min-h-screen')).toBeInTheDocument();
  });

  it('未登录时应该重定向到登录页', () => {
    render(
      <Wrapper>
        <App />
      </Wrapper>
    );
    // 应该渲染登录页面内容
    expect(screen.getByText('智能客服系统')).toBeInTheDocument();
  });
});

describe('登录页面测试', () => {
  it('应该显示登录表单', async () => {
    const { container } = render(
      <Wrapper>
        <App />
      </Wrapper>
    );
    
    // 检查登录表单元素
    const usernameInput = container.querySelector('input[type="text"]');
    const passwordInput = container.querySelector('input[type="password"]');
    const loginButton = screen.getByText('登录');
    
    expect(usernameInput).toBeInTheDocument();
    expect(passwordInput).toBeInTheDocument();
    expect(loginButton).toBeInTheDocument();
  });

  it('应该显示测试账号提示', () => {
    render(
      <Wrapper>
        <App />
      </Wrapper>
    );
    
    expect(screen.getByText(/测试账号/i)).toBeInTheDocument();
    expect(screen.getByText('admin')).toBeInTheDocument();
  });
});