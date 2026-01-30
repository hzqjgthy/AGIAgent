import React, { useState, useEffect } from 'react'
import { 
  Card, 
  Button, 
  Table, 
  Upload, 
  Input, 
  Space, 
  Modal, 
  Form, 
  message, 
  Tag, 
  Statistic, 
  Row, 
  Col,
  Typography,
  Divider
} from 'antd'
import { 
  UploadOutlined, 
  FileTextOutlined, 
  SearchOutlined, 
  PlusOutlined,
  DeleteOutlined,
  DatabaseOutlined
} from '@ant-design/icons'
import type { UploadProps } from 'antd'
import { knowledgeApi } from '../services/api'

const { TextArea } = Input
const { Title, Text } = Typography

interface Document {
  id: string
  title: string
  content: string
  metadata?: any
}

const KnowledgePage: React.FC = () => {
  const [documents, setDocuments] = useState<Document[]>([])
  const [searchResults, setSearchResults] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [uploadModalVisible, setUploadModalVisible] = useState(false)
  const [addModalVisible, setAddModalVisible] = useState(false)
  const [stats, setStats] = useState<any>({})
  const [form] = Form.useForm()

  useEffect(() => {
    fetchStats()
  }, [])

  const fetchStats = async () => {
    try {
      const response = await knowledgeApi.getStats()
      setStats(response.data)
    } catch (error) {
      console.error('获取统计信息失败:', error)
    }
  }

  const uploadProps: UploadProps = {
    name: 'file',
    action: 'http://localhost:8000/api/knowledge/upload',
    headers: {
      authorization: 'authorization-text',
    },
    onChange(info) {
      if (info.file.status === 'done') {
        message.success(`${info.file.name} 上传成功`)
        fetchStats()
      } else if (info.file.status === 'error') {
        message.error(`${info.file.name} 上传失败`)
      }
    },
  }

  const handleAddDocument = async () => {
    try {
      const values = await form.validateFields()
      setLoading(true)
      
      await knowledgeApi.addDocument({
        id: `doc_${Date.now()}`,
        title: values.title,
        content: values.content,
        metadata: { source: 'manual' }
      })
      
      message.success('文档添加成功')
      setAddModalVisible(false)
      form.resetFields()
      fetchStats()
    } catch (error) {
      message.error('文档添加失败')
    } finally {
      setLoading(false)
    }
  }

  const handleSearch = async () => {
    const query = form.getFieldValue('search_query')
    if (!query) {
      message.warning('请输入搜索内容')
      return
    }

    setLoading(true)
    try {
      const response = await knowledgeApi.search(query)
      setSearchResults(response.data.results || [])
      message.success(`找到 ${response.data.count} 条结果`)
    } catch (error) {
      message.error('搜索失败')
    } finally {
      setLoading(false)
    }
  }

  const handleClear = async () => {
    Modal.confirm({
      title: '确认清空',
      content: '确定要清空所有知识库吗？此操作不可恢复。',
      onOk: async () => {
        try {
          await knowledgeApi.clear()
          message.success('知识库已清空')
          fetchStats()
          setSearchResults([])
        } catch (error) {
          message.error('清空失败')
        }
      }
    })
  }

  const columns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 200,
      ellipsis: true
    },
    {
      title: '内容',
      dataIndex: 'content',
      key: 'content',
      ellipsis: true,
      render: (text: string) => (
        <Text ellipsis={{ tooltip: text }}>
          {text}
        </Text>
      )
    },
    {
      title: '来源',
      dataIndex: ['metadata', 'source'],
      key: 'source',
      render: (source: string) => (
        <Tag color='blue'>{source || '未知'}</Tag>
      )
    }
  ]

  return (
    <div>
      <Title level={2}>知识库管理</Title>
      
      {/* 统计信息 */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={8}>
          <Card>
            <Statistic
              title='向量数据库文档数'
              value={stats.vector_database?.document_count || 0}
              prefix={<DatabaseOutlined />}
              suffix='篇'
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Statistic
              title='图数据库节点数'
              value={stats.graph_database?.node_count || 0}
              prefix={<FileTextOutlined />}
              suffix='个'
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Statistic
              title='关系数'
              value={stats.graph_database?.relationship_count || 0}
              prefix={<SearchOutlined />}
              suffix='条'
            />
          </Card>
        </Col>
      </Row>

      {/* 操作区域 */}
      <Card title='知识库操作' style={{ marginBottom: 16 }}>
        <Space size='large'>
          <Button 
            type='primary' 
            icon={<UploadOutlined />}
            onClick={() => setUploadModalVisible(true)}
          >
            上传文档
          </Button>
          <Button 
            icon={<PlusOutlined />}
            onClick={() => setAddModalVisible(true)}
          >
            添加文本
          </Button>
          <Upload {...uploadProps} style={{ display: 'none' }}>
            <Button icon={<UploadOutlined />}>文件上传</Button>
          </Upload>
          <Button 
            danger
            icon={<DeleteOutlined />}
            onClick={handleClear}
          >
            清空知识库
          </Button>
        </Space>
      </Card>

      {/* 搜索区域 */}
      <Card title='知识检索' style={{ marginBottom: 16 }}>
        <Space.Compact style={{ width: '100%' }}>
          <Input 
            placeholder='输入搜索内容...'
            onPressEnter={handleSearch}
            onChange={(e) => form.setFieldsValue({ search_query: e.target.value })}
          />
          <Button 
            type='primary' 
            icon={<SearchOutlined />}
            onClick={handleSearch}
            loading={loading}
          >
            搜索
          </Button>
        </Space.Compact>
        
        {searchResults.length > 0 && (
          <div style={{ marginTop: 16 }}>
            <Divider>搜索结果</Divider>
            <Table
              dataSource={searchResults}
              columns={columns}
              rowKey='id'
              pagination={{ pageSize: 5 }}
              size='small'
            />
          </div>
        )}
      </Card>

      {/* 上传文档模态框 */}
      <Modal
        title='上传文档'
        open={uploadModalVisible}
        onCancel={() => setUploadModalVisible(false)}
        footer={null}
      >
        <Upload.Dragger {...uploadProps}>
          <p className='ant-upload-drag-icon'>
            <UploadOutlined />
          </p>
          <p className='ant-upload-text'>点击或拖拽文件到此区域上传</p>
          <p className='ant-upload-hint'>
            支持 TXT, MD, PDF, DOCX 等格式
          </p>
        </Upload.Dragger>
      </Modal>

      {/* 添加文本模态框 */}
      <Modal
        title='添加文本文档'
        open={addModalVisible}
        onOk={handleAddDocument}
        onCancel={() => {
          setAddModalVisible(false)
          form.resetFields()
        }}
        confirmLoading={loading}
      >
        <Form form={form} layout='vertical'>
          <Form.Item
            name='title'
            label='标题'
            rules={[{ required: true, message: '请输入标题' }]}
          >
            <Input placeholder='文档标题' />
          </Form.Item>
          <Form.Item
            name='content'
            label='内容'
            rules={[{ required: true, message: '请输入内容' }]}
          >
            <TextArea 
              rows={6} 
              placeholder='文档内容...'
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default KnowledgePage