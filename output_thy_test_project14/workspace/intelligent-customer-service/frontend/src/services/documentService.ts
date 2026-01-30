import api from './api'
import type { Document } from '@/types'

export const documentService = {
  // 上传文档
  uploadDocument: async (file: File): Promise<{ id: string; filename: string; status: string }> => {
    const formData = new FormData()
    formData.append('file', file)
    
    return api.post('/documents/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  // 获取文档列表
  getDocuments: async (params?: { skip?: number; limit?: number; status?: string }) => {
    return api.get('/documents', { params })
  },

  // 获取单个文档详情
  getDocument: async (documentId: string) => {
    return api.get(`/documents/${documentId}`)
  },

  // 删除文档
  deleteDocument: async (documentId: string) => {
    return api.delete(`/documents/${documentId}`)
  },

  // 更新文档状态
  updateDocumentStatus: async (documentId: string, status: string) => {
    return api.put(`/documents/${documentId}`, { status })
  }
}