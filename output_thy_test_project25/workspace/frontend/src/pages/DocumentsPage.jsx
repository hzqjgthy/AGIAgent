import { useState, useEffect } from 'react'
import { apiService } from '../services/api'
import './DocumentsPage.css'

function DocumentsPage() {
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)
  
  useEffect(() => {
    fetchDocuments()
  }, [])
  
  const fetchDocuments = async () => {
    try {
      setLoading(true)
      const response = await apiService.getDocuments()
      setDocuments(response.documents)
    } catch (error) {
      console.error('获取文档列表失败:', error)
    } finally {
      setLoading(false)
    }
  }
  
  const handleFileSelect = (e) => {
    setSelectedFile(e.target.files[0])
  }
  
  const handleUpload = async () => {
    if (!selectedFile) return
    
    setUploading(true)
    try {
      const formData = new FormData()
      formData.append('file', selectedFile)
      
      await apiService.uploadDocument(formData)
      alert('文档上传成功！')
      setSelectedFile(null)
      fetchDocuments()
    } catch (error) {
      console.error('上传文档失败:', error)
      alert('上传文档失败：' + error.message)
    } finally {
      setUploading(false)
    }
  }
  
  const handleDelete = async (docId) => {
    if (!confirm('确定要删除这个文档吗？')) return
    
    try {
      await apiService.deleteDocument(docId)
      fetchDocuments()
    } catch (error) {
      console.error('删除文档失败:', error)
      alert('删除文档失败')
    }
  }
  
  const formatFileSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }
  
  return (
    <div className="documents-page">
      <div className="page-header">
        <h2>📄 文档管理</h2>
        <p>上传和管理您的知识库文档</p>
      </div>
      
      <div className="upload-section">
        <div className="upload-card">
          <h3>上传新文档</h3>
          <p>支持 PDF、DOCX、TXT、MD 格式</p>
          <div className="upload-area">
            <input
              type="file"
              accept=".pdf,.docx,.doc,.txt,.md"
              onChange={handleFileSelect}
              disabled={uploading}
            />
            <button
              className="btn btn-primary"
              onClick={handleUpload}
              disabled={!selectedFile || uploading}
            >
              {uploading ? '上传中...' : '上传文档'}
            </button>
          </div>
          {selectedFile && (
            <div className="selected-file">
              已选择: {selectedFile.name}
            </div>
          )}
        </div>
      </div>
      
      <div className="documents-list">
        <h3>文档列表 ({documents.length})</h3>
        
        {loading ? (
          <div className="loading">加载中...</div>
        ) : documents.length === 0 ? (
          <div className="empty-state">
            <p>暂无文档，请上传您的第一个文档</p>
          </div>
        ) : (
          <div className="documents-grid">
            {documents.map(doc => (
              <div key={doc.id} className="document-card">
                <div className="document-icon">
                  {doc.file_type === '.pdf' ? '📕' : 
                   doc.file_type === '.docx' ? '📘' : '📝'}
                </div>
                <div className="document-info">
                  <h4>{doc.filename}</h4>
                  <div className="document-meta">
                    <span>类型: {doc.file_type}</span>
                    <span>分块: {doc.chunk_count}</span>
                  </div>
                  <div className="document-status">
                    <span className={`status-badge ${doc.is_processed ? 'completed' : 'processing'}`}>
                      {doc.status === 'completed' ? '✅ 已处理' : '⏳ 处理中'}
                    </span>
                  </div>
                  <div className="document-date">
                    {new Date(doc.created_at).toLocaleString('zh-CN')}
                  </div>
                </div>
                <button
                  className="btn-delete"
                  onClick={() => handleDelete(doc.id)}
                >
                  删除
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>  )
}

export default DocumentsPage