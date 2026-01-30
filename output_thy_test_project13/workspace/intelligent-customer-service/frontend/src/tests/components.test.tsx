/**
 * 智能客服系统 - 组件测试
 */

import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';

// Mock API
vi.mock('../services/api', () => ({
  knowledgeAPI: {
    list: vi.fn(() => Promise.resolve({ data: { items: [], total: 0 } })),
    create: vi.fn(() => Promise.resolve({ data: { id: '1', name: '测试KB' } })),
  },
  documentAPI: {
    list: vi.fn(() => Promise.resolve({ data: { items: [], total: 0 } })),
  },
}));

describe('知识库页面组件测试', () => {
  it('应该渲染知识库列表', async () => {
    const KnowledgeBasePage = (await import('../pages/KnowledgeBasePage')).default;
    
    render(
      <ConfigProvider locale={zhCN}>
        <KnowledgeBasePage />
      </ConfigProvider>
    );
    
    expect(screen.getByText('知识库管理')).toBeInTheDocument();
  });
});

describe('文档中心页面组件测试', () => {
  it('应该渲染文档上传区域', async () => {
    const DocumentPage = (await import('../pages/DocumentPage')).default;
    
    render(
      <ConfigProvider locale={zhCN}>
        <DocumentPage />
      </ConfigProvider>
    );
    
    expect(screen.getByText('文档中心')).toBeInTheDocument();
  });
});

describe('对话页面组件测试', () => {
  it('应该渲染对话界面', async () => {
    const ChatPage = (await import('../pages/ChatPage')).default;
    
    render(
      <ConfigProvider locale={zhCN}>
        <ChatPage />
      </ConfigProvider>
    );
    
    expect(screen.getByText('智能对话')).toBeInTheDocument();
  });
});

describe('工单系统页面组件测试', () => {
  it('应该渲染工单列表', async () => {
    const TicketPage = (await import('../pages/TicketPage')).default;
    
    render(
      <ConfigProvider locale={zhCN}>
        <TicketPage />
      </ConfigProvider>
    );
    
    expect(screen.getByText('工单系统')).toBeInTheDocument();
  });
});