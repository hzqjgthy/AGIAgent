import React, { useState, useEffect } from 'react'
import {
  Card,
  Table,
  Button,
  Upload,
  Modal,
  Form,
  Input,
  Space,
  Tag,
  message,
  Popconfirm,
  Statistic,
  Row,
  Col,
  Progress
} from 'antd'
import {
  UploadOutlined,
  DeleteOutlined,
  FileTextOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
  ExclamationCircleOutlined
} from '@ant-design/icons'
import { knowledgeApi } from '../services/knowledgeApi'

const { TextArea } = Input

const KnowledgePage = () => {
  const [documents, setDocuments] = useState([])
  const [stats, setStats] = useState(null)
  const [uploadModalVisible, setUploadModalVisible] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [fileList, setFileList] = useState([])
  const [form] = Form.useForm()

  useEffect(() => {
    fetchDocuments()
    fetchStats()
  }, [])

  const fetchDocuments = async () => {
    try {
      const data = await knowledgeApi.getDocuments()
      setDocuments(data)
    } catch (error) {
      message.error('获取文档列表失败')
    }
  }

  const fetchStats = async () => {
    try {
      const data = await knowledgeApi.getStats()
      setStats(data)
    } catch (error) {
      message.error('获取统计信息失败')
    }
  }

  const handleUpload = async () => {
    const values = await form.validateFields()
    
    if (fileList.length === 0) {
      message.warning('请选择文件')
      return
    }

    setUploading(true)

    try {
      for (const file of fileList) {
        await knowledgeApi.uploadDocument(file.originFileObj, {
          title: values.title,
          description: values.description,
          category: values.category
        })
      }
      
      message.success('文档上传成功')
      setUploadModalVisible(false)
      setFileList([])
      form.resetFields()
      fetchDocuments()
      fetchStats()
    } catch (error) {
      message.error('文档上传失败: ' + error.message)
    } finally {
      setUploading(false)
    }
  }

  const handleDelete = async (documentId) => {
    try {
      await knowledgeApi.deleteDocument(documentId)
      message.success('文档删除成功')
      fetchDocuments()
      fetchStats()
    } catch (error) {
      message.error('文档删除失败')
    }
  }

  const getStatusTag = (status) => {
    const statusConfig = {
      processing: { icon: <LoadingOutlined />, color: 'processing', text: '处理中' },
      completed: { icon: <CheckCircleOutlined />, color: 'success', text: '已完成' },
      failed: { icon: <ExclamationCircleOutlined />, color: 'error', text: '失败' }
    }
    const config = statusConfig[status] || statusConfig.processing
    return (
      <Tag icon={config.icon} color={config.color}>
        {config.text}
      </Tag>
    )
  }

  const columns = [
    {
      title: '文档名称',
      dataIndex: 'title',
      key: 'title',
      render: (text, record) => (
        <Space>
          <FileTextOutlined />
          <span>{text}</span>
        </Space>
      )
    },
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename'
    },
    {
      title: '分类',
      dataIndex: 'category',
      key: 'category',
      render: (category) => category ? <Tag color='blue'>{category}</Tag> : '-'
    },
    {
      title: '文件大小',
      dataIndex: 'file_size',
      key: 'file_size',
      render: (size) => `${(size / 1024).toFixed(2)} KB`
    },
    {
      title: '知识块数',
      dataIndex: 'chunk_count',
      key: 'chunk_count'
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => getStatusTag(status)
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date) => new Date(date).toLocaleString()
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Popconfirm
          title='确定要删除这个文档吗?'
          onConfirm={() => handleDelete(record.id)}
          okText='确定'
          cancelText='取消'
        >
          <Button type='link' danger icon={<DeleteOutlined />}>
            删除
          </Button>
        </Popconfirm>
      )
    }
  ]

  return (
    <div>
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title='总文档数'
              value={stats?.total_documents || 0}
              prefix={<FileTextOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title='总知识块'
              value={stats?.total_chunks || 0}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title='处理中'
              value={stats?.processing_documents || 0}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title='已完成'
              value={stats?.completed_documents || 0}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
      </Row>

      <Card
        title='知识库文档'
        extra={
          <Button 
            type='primary' 
            icon={<UploadOutlined />}
            onClick={() => setUploadModalVisible(true)}
          >
            上传文档
          </Button>
        }
      >
        <Table
          columns={columns}
          dataSource={documents}
          rowKey='id'
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 个文档`
          }}
        />
      </Card>

      <Modal
        title='上传文档'
        open={uploadModalVisible}
        onOk={handleUpload}
        onCancel={() => {
          setUploadModalVisible(false)
          setFileList([])
          form.resetFields()
        }}
        confirmLoading={uploading}
        width={600}
      >
        <Form form={form} layout='vertical'>
          <Form.Item
            name='title'
            label='文档标题'
            rules={[{ required: true, message: '请输入文档标题' }]}
          >
            <Input placeholder='请输入文档标题' />
          </Form.Item>
          
          <Form.Item name='category' label='文档分类'>
            <Input placeholder='请输入文档分类' />
          </Form.Item>
          
          <Form.Item name='description' label='文档描述'>
            <TextArea rows={3} placeholder='请输入文档描述' />
          </Form.Item>
          
          <Form.Item label='选择文件' required>
            <Upload
              fileList={fileList}
              onChange={({ fileList }) => setFileList(fileList)}
              beforeUpload={() => false}
              onRemove={(file) => {
                const index = fileList.indexOf(file)
                const newFileList = fileList.slice()
                newFileList.splice(index, 1)
                setFileList(newFileList)
              }}
            >
              <Button icon={<UploadOutlined />}>选择文件</Button>
            </Upload>
            <div style={{ marginTop: 8, color: '#999', fontSize: 12 }}>
              支持的文件格式: PDF, TXT, MD, DOCX (最大10MB)
            </div>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default KnowledgePage