import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { ConfigProvider } from 'antd'
import KnowledgePage from '../pages/KnowledgePage'

// Mock knowledgeApi
const mockGetDocuments = vi.fn()
const mockGetStats = vi.fn()
const mockUploadDocument = vi.fn()
const mockDeleteDocument = vi.fn()

vi.mock('../services/knowledgeApi', () => ({
  knowledgeApi: {
    getDocuments: () => mockGetDocuments(),
    getStats: () => mockGetStats(),
    getGraphStats: vi.fn(),
    uploadDocument: () => mockUploadDocument(),
    deleteDocument: () => mockDeleteDocument()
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

describe('KnowledgePage Component', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGetStats.mockResolvedValue({
      total_documents: 10,
      total_chunks: 100,
      processing_documents: 2,
      completed_documents: 8
    })
    mockGetDocuments.mockResolvedValue([
      {
        id: '1',
        title: '测试文档1',
        filename: 'test1.pdf',
        category: '产品',
        file_size: 1024,
        chunk_count: 10,
        status: 'completed',
        created_at: '2024-01-01T00:00:00Z'
      }
    ])
  })

  it('应该正确渲染知识库页面', async () => {
    renderWithProviders(<KnowledgePage />)
    
    await waitFor(() => {
      expect(screen.getByText('知识库文档')).toBeInTheDocument()
    })
  })

  it('应该显示统计卡片', async () => {
    renderWithProviders(<KnowledgePage />)
    
    await waitFor(() => {
      expect(screen.getByText('总文档数')).toBeInTheDocument()
      expect(screen.getByText('总知识块')).toBeInTheDocument()
      expect(screen.getByText('处理中')).toBeInTheDocument()
      expect(screen.getByText('已完成')).toBeInTheDocument()
    })
  })

  it('应该显示上传文档按钮', async () => {
    renderWithProviders(<KnowledgePage />)
    
    await waitFor(() => {
      expect(screen.getByText('上传文档')).toBeInTheDocument()
    })
  })

  it('点击上传按钮应该打开模态框', async () => {
    renderWithProviders(<KnowledgePage />)
    
    await waitFor(() => {
      const uploadButton = screen.getByText('上传文档')
      fireEvent.click(uploadButton)
    })
    
    await waitFor(() => {
      expect(screen.getByText('文档标题')).toBeInTheDocument()
    })
  })

  it('应该显示文档列表', async () => {
    renderWithProviders(<KnowledgePage />)
    
    await waitFor(() => {
      expect(screen.getByText('测试文档1')).toBeInTheDocument()
    })
  })

  it('应该能够删除文档', async () => {
    mockDeleteDocument.mockResolvedValue(true)
    
    renderWithProviders(<KnowledgePage />)
    
    await waitFor(() => {
      const deleteButton = screen.getByText('删除')
      fireEvent.click(deleteButton)
    })
    
    await waitFor(() => {
      expect(screen.getByText('确定')).toBeInTheDocument()
    })
  })

  it('应该显示文档状态标签', async () => {
    renderWithProviders(<KnowledgePage />)
    
    await waitFor(() => {
      expect(screen.getByText('已完成')).toBeInTheDocument()
    })
  })
})