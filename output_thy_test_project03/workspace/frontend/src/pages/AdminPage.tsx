import React, { useState, useEffect } from 'react'
import { 
  Card, 
  Table, 
  Button, 
  Space, 
  Modal, 
  Form, 
  Input, 
  Select, 
  message, 
  Tag, 
  Statistic, 
  Row, 
  Col,
  Typography,
  Tabs,
  List,
  Avatar
} from 'antd'
import { 
  UserOutlined, 
  MessageOutlined, 
  BarChartOutlined,
  SettingOutlined,
  DeleteOutlined,
  EyeOutlined
} from '@ant-design/icons'

const { Title } = Typography
const { TabPane } = Tabs

interface User {
  id: string
  username: string
  email: string
  role: string
  created_at: string
}

interface Conversation {
  id: string
  user_id: string
  message_count: number
  created_at: string
}

const AdminPage: React.FC = () => {
  const [users, setUsers] = useState<User[]>([])
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [systemStats, setSystemStats] = useState<any>({})
  const [userModalVisible, setUserModalVisible] = useState(false)
  const [selectedConversation, setSelectedConversation] = useState<any>(null)
  const [conversationModalVisible, setConversationModalVisible] = useState(false)
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()

  useEffect(() => {
    fetchUsers()
    fetchConversations()
    fetchSystemStats()
  }, [])

  const fetchUsers = async () => {
    setLoading(true)
    try {
      // 模拟API调用
      setTimeout(() => {
        setUsers([
          { id: '1', username: 'admin', email: 'admin@example.com', role: 'admin', created_at: '2024-01-01' },
          { id: '2', username: 'user1', email: 'user1@example.com', role: 'user', created_at: '2024-01-02' }
        ])
        setLoading(false)
      }, 500)
    } catch (error) {
      message.error('获取用户列表失败')
      setLoading(false)
    }
  }

  const fetchConversations = async () => {
    try {
      // 模拟API调用
      setConversations([
        { id: '1', user_id: '2', message_count: 5, created_at: '2024-01-03' }
      ])
    } catch (error) {
      message.error('获取对话列表失败')
    }
  }

  const fetchSystemStats = async () => {
    try {
      // 模拟API调用
      setSystemStats({
        total_users: 100,
        total_conversations: 500,
        total_messages: 5000,
        success_rate: 98.5
      })
    } catch (error) {
      message.error('获取统计信息失败')
    }
  }

  const handleAddUser = async () => {
    try {
      const values = await form.validateFields()
      setLoading(true)
      
      // 模拟API调用
      setTimeout(() => {
        setUsers([...users, {
          id: Date.now().toString(),
          username: values.username,
          email: values.email,
          role: values.role,
          created_at: new Date().toISOString()
        }])
        message.success('用户添加成功')
        setUserModalVisible(false)
        form.resetFields()
        setLoading(false)
      }, 500)
    } catch (error) {
      message.error('用户添加失败')
      setLoading(false)
    }
  }

  const handleDeleteUser = (id: string) => {
    Modal.confirm({
      title: '确认删除',
      content: '确定要删除该用户吗？',
      onOk: () => {
        setUsers(users.filter(u => u.id !== id))
        message.success('用户删除成功')
      }
    })
  }

  const handleViewConversation = (conversation: Conversation) => {
    setSelectedConversation(conversation)
    setConversationModalVisible(true)
  }

  const userColumns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80
    },
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username'
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email'
    },
    {
      title: '角色',
      dataIndex: 'role',
      key: 'role',
      render: (role: string) => (
        <Tag color={role === 'admin' ? 'red' : 'blue'}>
          {role === 'admin' ? '管理员' : '用户'}
        </Tag>
      )
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at'
    },
    {
      title: '操作',
      key: 'actions',
      render: (_: any, record: User) => (
        <Space>
          <Button
            danger
            size='small'
            icon={<DeleteOutlined />}
            onClick={() => handleDeleteUser(record.id)}
          >
            删除
          </Button>
        </Space>
      )
    }
  ]

  const conversationColumns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80
    },
    {
      title: '用户ID',
      dataIndex: 'user_id',
      key: 'user_id'
    },
    {
      title: '消息数',
      dataIndex: 'message_count',
      key: 'message_count'
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at'
    },
    {
      title: '操作',
      key: 'actions',
      render: (_: any, record: Conversation) => (
        <Button
          type='link'
          icon={<EyeOutlined />}
          onClick={() => handleViewConversation(record)}
        >
          查看
        </Button>
      )
    }
  ]

  return (
    <div>
      <Title level={2}>系统管理</Title>

      {/* 系统统计 */}
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title='总用户数'
              value={systemStats.total_users}
              prefix={<UserOutlined />}
              suffix='人'
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title='总对话数'
              value={systemStats.total_conversations}
              prefix={<MessageOutlined />}
              suffix='次'
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title='总消息数'
              value={systemStats.total_messages}
              prefix={<BarChartOutlined />}
              suffix='条'
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title='成功率'
              value={systemStats.success_rate}
              suffix='%'
            />
          </Card>
        </Col>
      </Row>

      {/* 管理选项卡 */}
      <Card>
        <Tabs defaultActiveKey='users'>
          <TabPane tab='用户管理' key='users'>
            <div style={{ marginBottom: 16 }}>
              <Button
                type='primary'
                icon={<UserOutlined />}
                onClick={() => setUserModalVisible(true)}
              >
                添加用户
              </Button>
            </div>
            <Table
              dataSource={users}
              columns={userColumns}
              rowKey='id'
              loading={loading}
              pagination={{ pageSize: 10 }}
            />
          </TabPane>

          <TabPane tab='对话管理' key='conversations'>
            <Table
              dataSource={conversations}
              columns={conversationColumns}
              rowKey='id'
              pagination={{ pageSize: 10 }}
            />
          </TabPane>

          <TabPane tab='系统设置' key='settings'>
            <Card title='系统配置'>
              <Form layout='vertical'>
                <Form.Item label='系统名称'>
                  <Input defaultValue='智能客服系统' />
                </Form.Item>
                <Form.Item label='最大会话时长（分钟）'>
                  <Input type='number' defaultValue={30} />
                </Form.Item>
                <Form.Item label='默认RAG模式'>
                  <Select defaultValue='hybrid'>
                    <Select.Option value='rag'>RAG</Select.Option>
                    <Select.Option value='graphrag'>GraphRAG</Select.Option>
                    <Select.Option value='hybrid'>混合模式</Select.Option>
                  </Select>
                </Form.Item>
                <Button type='primary'>保存设置</Button>
              </Form>
            </Card>
          </TabPane>
        </Tabs>
      </Card>

      {/* 添加用户模态框 */}
      <Modal
        title='添加用户'
        open={userModalVisible}
        onOk={handleAddUser}
        onCancel={() => {
          setUserModalVisible(false)
          form.resetFields()
        }}
        confirmLoading={loading}
      >
        <Form form={form} layout='vertical'>
          <Form.Item
            name='username'
            label='用户名'
            rules={[{ required: true, message: '请输入用户名' }]}
          >
            <Input placeholder='用户名' />
          </Form.Item>
          <Form.Item
            name='email'
            label='邮箱'
            rules={[
              { required: true, message: '请输入邮箱' },
              { type: 'email', message: '请输入有效的邮箱地址' }
            ]}
          >
            <Input placeholder='邮箱地址' />
          </Form.Item>
          <Form.Item
            name='password'
            label='密码'
            rules={[{ required: true, message: '请输入密码' }]}
          >
            <Input.Password placeholder='密码' />
          </Form.Item>
          <Form.Item
            name='role'
            label='角色'
            rules={[{ required: true, message: '请选择角色' }]}
          >
            <Select placeholder='选择角色'>
              <Select.Option value='user'>普通用户</Select.Option>
              <Select.Option value='admin'>管理员</Select.Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>

      {/* 对话详情模态框 */}
      <Modal
        title='对话详情'
        open={conversationModalVisible}
        onCancel={() => setConversationModalVisible(false)}
        footer={null}
        width={800}
      >
        {selectedConversation && (
          <List>
            <List.Item>
              <List.Item.Meta
                avatar={<Avatar icon={<MessageOutlined />} />}
                title={`对话 ID: ${selectedConversation.id}`}
                description={`用户 ID: ${selectedConversation.user_id}`}
              />
            </List.Item>
          </List>
        )}
      </Modal>
    </div>
  )
}

export default AdminPage