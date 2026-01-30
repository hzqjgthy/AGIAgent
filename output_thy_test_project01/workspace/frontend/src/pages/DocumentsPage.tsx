import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { knowledgeBaseAPI, documentAPI } from '../services/api'

interface Document {
  id: number
  filename: string
  file_type: string
  file_size: number
  status: string
  created_at: string
}

interface KnowledgeBase {
  id: number
  name: string
}

export default function DocumentsPage() {
  const [searchParams] = useSearchParams()
  const kbId = searchParams.get('kb')
  const [documents, setDocuments] = useState<Document[]>([])
  const [knowledgeBase, setKnowledgeBase] = useState<KnowledgeBase | null>(null)
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)

  useEffect(() => {
    if (kbId) {
      loadKnowledgeBase()
      loadDocuments()
    }
  }, [kbId])

  const loadKnowledgeBase = async () => {
    try {
      const response = await knowledgeBaseAPI.get(Number(kbId))
      setKnowledgeBase(response.data)
    } catch (error) {
      console.error('Failed to load knowledge base:', error)
    }
  }

  const loadDocuments = async () => {
    setLoading(true)
    try {
      const response = await documentAPI.list(Number(kbId))
      setDocuments(response.data)
    } catch (error) {
      console.error('Failed to load documents:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0])
    }
  }

  const handleUpload = async () => {
    if (!selectedFile) return

    setUploading(true)
    try {
      await documentAPI.upload(Number(kbId), selectedFile)
      setSelectedFile(null)
      loadDocuments()
    } catch (error) {
      console.error('Failed to upload document:', error)
      alert('上传文档失败')
    } finally {
      setUploading(false)
    }
  }

  const handleDelete = async (docId: number) => {
    if (!confirm('确定要删除这个文档吗？')) return

    try {
      await documentAPI.delete(Number(kbId), docId)
      loadDocuments()
    } catch (error) {
      console.error('Failed to delete document:', error)
      alert('删除文档失败')
    }
  }

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'processed':
        return 'bg-green-100 text-green-800'
      case 'processing':
        return 'bg-yellow-100 text-yellow-800'
      case 'failed':
        return 'bg-red-100 text-red-800'
      default:
        return 'bg-gray-100 text-gray-800'
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-4">
              <Link to="/knowledge-bases" className="text-gray-600 hover:text-gray-900">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                </svg>
              </Link>
              <div>
                <h1 className="text-2xl font-bold text-gray-900">文档管理</h1>
                {knowledgeBase && (
                  <p className="text-sm text-gray-600">{knowledgeBase.name}</p>
                )}
              </div>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Upload Section */}
        <div className="card mb-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">上传文档</h2>
          <div className="flex gap-4">
            <input
              type="file"
              onChange={handleFileSelect}
              accept=".pdf,.txt,.md,.docx,.html"
              className="flex-1"
            />
            <button
              onClick={handleUpload}
              disabled={!selectedFile || uploading}
              className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {uploading ? '上传中...' : '上传'}
            </button>
          </div>
          <p className="text-sm text-gray-500 mt-2">
            支持格式: PDF, TXT, Markdown, DOCX, HTML
          </p>
        </div>

        {/* Documents List */}
        <div className="card">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">文档列表</h2>
          
          {loading ? (
            <div className="text-center py-12">
              <div className="inline-block w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
              <p className="mt-4 text-gray-600">加载中...</p>
            </div>
          ) : documents.length === 0 ? (
            <div className="text-center py-12">
              <svg className="w-16 h-16 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              <h3 className="text-lg font-medium text-gray-900 mb-2">还没有文档</h3>
              <p className="text-gray-600">上传第一个文档开始使用</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-gray-200">
                    <th className="text-left py-3 px-4 font-medium text-gray-700">文件名</th>
                    <th className="text-left py-3 px-4 font-medium text-gray-700">类型</th>
                    <th className="text-left py-3 px-4 font-medium text-gray-700">大小</th>
                    <th className="text-left py-3 px-4 font-medium text-gray-700">状态</th>
                    <th className="text-left py-3 px-4 font-medium text-gray-700">上传时间</th>
                    <th className="text-left py-3 px-4 font-medium text-gray-700">操作</th>
                  </tr>
                </thead>
                <tbody>
                  {documents.map((doc) => (
                    <tr key={doc.id} className="border-b border-gray-100 hover:bg-gray-50">
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-3">
                          <svg className="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                          </svg>
                          <span className="font-medium text-gray-900">{doc.filename}</span>
                        </div>
                      </td>
                      <td className="py-3 px-4 text-gray-600">{doc.file_type}</td>
                      <td className="py-3 px-4 text-gray-600">{formatFileSize(doc.file_size)}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(doc.status)}`}>
                          {doc.status === 'processed' ? '已处理' : doc.status === 'processing' ? '处理中' : '失败'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-gray-600">{new Date(doc.created_at).toLocaleDateString()}</td>
                      <td className="py-3 px-4">
                        <button
                          onClick={() => handleDelete(doc.id)}
                          className="text-red-600 hover:text-red-700"
                        >
                          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                          </svg>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Quick Actions */}
        <div className="mt-6 flex gap-4">
          <Link
            to={`/chat?kb=${kbId}`}
            className="btn-primary"
          >
            开始对话
          </Link>
          <Link
            to="/knowledge-bases"
            className="btn-secondary"
          >
            返回知识库列表
          </Link>
        </div>
      </main>
    </div>
  )
}