import { useState, useEffect } from 'react'
import {
  Table,
  Button,
  Upload,
  Card,
  Space,
  Tag,
  Modal,
  Typography,
  message,
  Progress,
  Tooltip,
  Popconfirm
} from 'antd'
import {
  UploadOutlined,
  DeleteOutlined,
  FileTextOutlined,
  CheckCircleOutlined,
  ExclamationCircleOutlined,
  LoadingOutlined
} from '@ant-design/icons'
import type { UploadFile } from 'antd/es/upload/interface'
import { documentService } from '@/services/documentService'
import type { Document } from '@/types'

const { Title, Text } = Typography

const DocumentsPage = () => {
  const [documents, setDocuments] = useState<Document[]>([])
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  useEffect(() => {
    loadDocuments()
  }, [])

  const loadDocuments = async () => {
    try {
      setLoading(true)
      const data = await documentService.getDocuments({ limit: 100 })
      setDocuments(data.items || [])
    } catch (error) {
      message.error('加载文档列表失败')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  const handleUpload = async (file: File) => {
    try {
      setUploading(true)
      setUploadProgress(0)

      const response = await documentService.uploadDocument(file)
      setUploadProgress(100)

      message.success(`文档 "${file.name}" 上传成功，正在处理...`)

      setTimeout(() => {
        loadDocuments()
      }, 1000)

      return false
    } catch (error) {
      message.error('上传文档失败')
      console.error(error)
      return false
    } finally {
      setTimeout(() => {
        setUploading(false)
        setUploadProgress(0)
      }, 500)
    }
  }

  const handleDelete = async (documentId: string) => {
    try {
      await documentService.deleteDocument(documentId)
      message.success('删除成功')
      loadDocuments()
    } catch (error) {
      message.error('删除失败')
      console.error(error)
    }
  }

  const getStatusTag = (status: string) => {
    switch (status) {
      case 'completed':
        return <Tag color="success" icon={<CheckCircleOutlined />}>已完成</Tag>
      case 'processing':
        return <Tag color="processing" icon={<LoadingOutlined />}>处理中</Tag>
      case 'failed':
        return <Tag color="error" icon={<ExclamationCircleOutlined />}>失败</Tag>
      default:
        return <Tag>{status}</Tag>
    }
  }

  const formatFileSize = (bytes: number) => {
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
      ellipsis: true,
      render: (text: string) => (
        <Space>
          <FileTextOutlined />
          <Tooltip title={text}>
            <Text ellipsis style={{ maxWidth: 300 }}>{text}</Text>
          </Tooltip>
        </Space>
      )
    },
    {
      title: '文件类型',
      dataIndex: 'file_type',
      key: 'file_type',
      width: 100,
      render: (type: string) => <Tag color="blue">{type.toUpperCase()}</Tag>
    },
    {
      title: '文件大小',
      dataIndex: 'file_size',
      key: 'file_size',
      width: 120,
      render: (size: number) => formatFileSize(size)
    },
    {
      title: '分块数量',
      dataIndex: 'chunk_count',
      key: 'chunk_count',
      width: 100,
      render: (count: number) => count || '-'
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 120,
      render: (status: string) => getStatusTag(status)
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (date: string) => new Date(date).toLocaleString()
    },
    {
      title: '操作',
      key: 'action',
      width: 100,
      render: (_: any, record: Document) => (
        <Popconfirm
          title="确定要删除这个文档吗？"
          onConfirm={() => handleDelete(record.id)}
          okText="确定"
          cancelText="取消"
        >
          <Button 
            type="link" 
            danger 
            icon={<DeleteOutlined />}
            size="small"
          >
            删除
          </Button>
        </Popconfirm>
      )
    }
  ]

  const uploadProps = {
    accept: '.txt,.pdf,.doc,.docx,.md',
    beforeUpload: handleUpload,
    showUploadList: false,
    disabled: uploading
  }

  return (
    <div>
      <Card>
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between', 
          alignItems: 'center',
          marginBottom: 16 
        }}>
          <Title level={3} style={{ margin: 0 }}>
            文档管理
          </Title>
          <Upload {...uploadProps}>
            <Button 
              type="primary" 
              icon={<UploadOutlined />}
              loading={uploading}
            >
              {uploading ? '上传中...' : '上传文档'}
            </Button>
          </Upload>
        </div>

        {uploading && (
          <Card size="small" style={{ marginBottom: 16 }}>
            <Progress percent={uploadProgress} status="active" />
            <Text type="secondary">正在上传并处理文档...</Text>
          </Card>
        )}

        <Table
          columns={columns}
          dataSource={documents}
          rowKey="id"
          loading={loading}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 个文档`
          }}
        />

        <Card 
          size="small" 
          style={{ marginTop: 16, background: '#f5f5f5' }}
        >
          <Space direction="vertical" size="small">
            <Text strong>支持格式:</Text>
            <Text>TXT, PDF, DOC, DOCX, MD</Text>
            <Text type="secondary" style={{ fontSize: 12 }}>
              上传的文档将被自动解析、分块并存储到向量数据库中，用于RAG检索
            </Text>
          </Space>
        </Card>
      </Card>
    </div>
  )
}

export default DocumentsPage