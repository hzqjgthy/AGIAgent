import React, { useState, useEffect } from 'react'
import { Table, Button, Upload, message, Modal, Tag, Space, Card, Progress, Popconfirm, Typography } from 'antd'
import { UploadOutlined, DeleteOutlined, FileTextOutlined, CheckCircleOutlined, LoadingOutlined } from '@ant-design/icons'
import type { UploadProps } from 'antd'
import { documentAPI } from '../services/api'

const { Title, Text } = Typography

interface Document {
  filename: string
  size: number
  path: string
  upload_date?: string
  status?: 'indexed' | 'processing' | 'failed'
}

const DocumentsPage: React.FC = () => {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  useEffect(() => {
    fetchDocuments()
  }, [])

  const fetchDocuments = async () => {
    setLoading(true)
    try {
      const data = await documentAPI.listDocuments()
      setDocuments(data.documents || [])
    } catch (error: any) {
      message.error('获取文档列表失败: ' + error.message)
    } finally {
      setLoading(false)
    }
  }

  const handleUpload: UploadProps['customRequest'] = async (options) => {
    const { file, onSuccess, onError } = options
    setUploading(true)
    setUploadProgress(0)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const progressInterval = setInterval(() => {
        setUploadProgress((prev) => {
          if (prev >= 90) {
            clearInterval(progressInterval)
            return 90
          }
          return prev + 10
        })
      }, 200)

      await documentAPI.uploadDocument(formData)
      
      clearInterval(progressInterval)
      setUploadProgress(100)
      
      message.success('文档上传成功并开始索引')
      onSuccess?.('ok')
      
      setTimeout(() => {
        setUploading(false)
        setUploadProgress(0)
        fetchDocuments()
      }, 1000)
    } catch (error: any) {
      message.error('上传失败: ' + error.message)
      onError?.(error as Error)
      setUploading(false)
      setUploadProgress(0)
    }
  }

  const handleDelete = async (filename: string) => {
    try {
      await documentAPI.deleteDocument(filename)
      message.success('文档删除成功')
      fetchDocuments()
    } catch (error: any) {
      message.error('删除失败: ' + error.message)
    }
  }

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const columns = [
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename',
      render: (filename: string) => (
        <Space>
          <FileTextOutlined className="text-blue-500" />
          <span className="font-medium">{filename}</span>
        </Space>
      ),
    },
    {
      title: '文件大小',
      dataIndex: 'size',
      key: 'size',
      render: (size: number) => formatFileSize(size),
      responsive: ['md'],
    },
    {
      title: '路径',
      dataIndex: 'path',
      key: 'path',
      ellipsis: true,
      render: (path: string) => <Text type="secondary" ellipsis>{path}</Text>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        if (status === 'indexed') {
          return <Tag icon={<CheckCircleOutlined />} color="success">已索引</Tag>
        } else if (status === 'processing') {
          return <Tag icon={<LoadingOutlined />} color="processing">处理中</Tag>
        } else {
          return <Tag color="default">待处理</Tag>
        }
      },
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record: Document) => (
        <Popconfirm
          title="确认删除"
          description="确定要删除这个文档吗？"
          onConfirm={() => handleDelete(record.filename)}
          okText="确定"
          cancelText="取消"
        >
          <Button type="link" danger icon={<DeleteOutlined />}>
            删除
          </Button>
        </Popconfirm>
      ),
    },
  ]

  const uploadProps: UploadProps = {
    name: 'file',
    multiple: true,
    showUploadList: false,
    customRequest: handleUpload,
    accept: '.pdf,.doc,.docx,.txt,.md',
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <Title level={2} className="text-white mb-0">文档管理</Title>
          <Text className="text-white/70">上传和管理知识库文档</Text>
        </div>
      </div>

      {/* 上传区域 */}
      <Card className="glass-card">
        <div className="space-y-4">
          <div className="text-center py-8">
            <Upload {...uploadProps}>
              <Button 
                icon={<UploadOutlined />} 
                size="large"
                loading={uploading}
                className="btn-primary"
              >
                点击上传文档
              </Button>
            </Upload>
            <div className="mt-4 text-gray-400">
              <p>支持的格式: PDF, DOCX, TXT, MD</p>
              <p className="text-sm">文件上传后将自动进行索引处理</p>
            </div>
          </div>

          {uploading && (
            <div className="max-w-md mx-auto">
              <Progress percent={uploadProgress} status="active" />
              <p className="text-center text-sm text-gray-400 mt-2">
                正在上传并索引文档...
              </p>
            </div>
          )}
        </div>
      </Card>

      {/* 统计信息 */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="glass-card">
          <div className="text-center">
            <div className="text-3xl font-bold text-white mb-2">{documents.length}</div>
            <div className="text-white/70">总文档数</div>
          </div>
        </Card>
        <Card className="glass-card">
          <div className="text-center">
            <div className="text-3xl font-bold text-white mb-2">
              {formatFileSize(documents.reduce((sum, doc) => sum + doc.size, 0))}
            </div>
            <div className="text-white/70">总大小</div>
          </div>
        </Card>
        <Card className="glass-card">
          <div className="text-center">
            <div className="text-3xl font-bold text-white mb-2">
              {documents.filter(d => d.status === 'indexed').length}
            </div>
            <div className="text-white/70">已索引</div>
          </div>
        </Card>
      </div>

      {/* 文档列表 */}
      <Card className="glass-card" title={<span className="text-white">文档列表</span>}>
        <Table
          columns={columns}
          dataSource={documents}
          rowKey="filename"
          loading={loading}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 个文档`,
          }}
        />
      </Card>

      {/* 使用说明 */}
      <Card className="glass-card" title={<span className="text-white">使用说明</span>}>
        <div className="space-y-3 text-white/80">
          <p>1. <strong>支持格式</strong>：系统支持 PDF、DOCX、TXT 和 Markdown 格式的文档</p>
          <p>2. <strong>自动索引</strong>：上传的文档会自动提取内容并进行向量索引</p>
          <p>3. <strong>文件大小</strong>：建议单个文件不超过 10MB</p>
          <p>4. <strong>文本质量</strong>：请确保文档内容清晰、格式规范，以获得更好的检索效果</p>
          <p>5. <strong>定期更新</strong>：建议定期更新知识库，保持信息的时效性</p>
        </div>
      </Card>
    </div>
  )
}

export default DocumentsPage