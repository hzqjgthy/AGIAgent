import React, { useState, useEffect } from 'react';
import { 
  Layout, Card, Row, Col, Statistic, Table, 
  Button, Modal, Form, Input, Select, Tag, 
  Space, message, Tabs, Typography, Divider,
  Progress, Descriptions, Badge, Tooltip
} from 'antd';
import { 
  UserOutlined, MessageOutlined, DatabaseOutlined,
  DeleteOutlined, EyeOutlined, ReloadOutlined,
  BarChartOutlined, TeamOutlined, FileTextOutlined
} from '@ant-design/icons';
import { adminAPI, graphAPI } from '../services/api';
import './AdminDashboard.css';

const { Header, Content } = Layout;
const { Title, Text } = Typography;
const { TabPane } = Tabs;

const AdminDashboard = () => {
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState({
    total_users: 0,
    total_conversations: 0,
    total_knowledge_bases: 0,
    total_documents: 0,
    active_users: 0,
  });
  const [users, setUsers] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [logs, setLogs] = useState([]);
  const [graphStats, setGraphStats] = useState({
    total_entities: 0,
    total_relations: 0,
    entity_types: {},
  });
  const [selectedUser, setSelectedUser] = useState(null);
  const [userModalVisible, setUserModalVisible] = useState(false);
  const [conversationModalVisible, setConversationModalVisible] = useState(false);
  const [selectedConversation, setSelectedConversation] = useState(null);
  const [pagination, setPagination] = useState({
    current: 1,
    pageSize: 10,
    total: 0,
  });

  useEffect(() => {
    loadStatistics();
    loadUsers();
    loadConversations();
    loadGraphStatistics();
  }, []);

  const loadStatistics = async () => {
    try {
      setLoading(true);
      const data = await adminAPI.getStatistics();
      setStats(data);
    } catch (error) {
      message.error('加载统计数据失败');
    } finally {
      setLoading(false);
    }
  };

  const loadGraphStatistics = async () => {
    try {
      const data = await graphAPI.getStatistics();
      setGraphStats(data);
    } catch (error) {
      console.error('加载图谱统计失败', error);
    }
  };

  const loadUsers = async (page = 1, pageSize = 10) => {
    try {
      setLoading(true);
      const data = await adminAPI.getUsers({ 
        skip: (page - 1) * pageSize, 
        limit: pageSize 
      });
      setUsers(data.items || []);
      setPagination({
        current: page,
        pageSize: pageSize,
        total: data.total || 0,
      });
    } catch (error) {
      message.error('加载用户列表失败');
    } finally {
      setLoading(false);
    }
  };

  const loadConversations = async (page = 1, pageSize = 10) => {
    try {
      setLoading(true);
      const data = await adminAPI.getAllConversations({ 
        skip: (page - 1) * pageSize, 
        limit: pageSize 
      });
      setConversations(data.items || []);
      setPagination({
        current: page,
        pageSize: pageSize,
        total: data.total || 0,
      });
    } catch (error) {
      message.error('加载对话列表失败');
    } finally {
      setLoading(false);
    }
  };

  const loadLogs = async (page = 1, pageSize = 10) => {
    try {
      setLoading(true);
      const data = await adminAPI.getLogs({ 
        skip: (page - 1) * pageSize, 
        limit: pageSize 
      });
      setLogs(data.items || []);
      setPagination({
        current: page,
        pageSize: pageSize,
        total: data.total || 0,
      });
    } catch (error) {
      message.error('加载日志失败');
    } finally {
      setLoading(false);
    }
  };

  const handleToggleUser = async (userId) => {
    try {
      await adminAPI.toggleUser(userId);
      message.success('用户状态已更新');
      loadUsers(pagination.current, pagination.pageSize);
    } catch (error) {
      message.error('更新用户状态失败');
    }
  };

  const handleDeleteConversation = async (conversationId) => {
    try {
      await adminAPI.deleteConversation(conversationId);
      message.success('对话已删除');
      loadConversations(pagination.current, pagination.pageSize);
    } catch (error) {
      message.error('删除对话失败');
    }
  };

  const showUserDetails = (user) => {
    setSelectedUser(user);
    setUserModalVisible(true);
  };

  const showConversationDetails = (conversation) => {
    setSelectedConversation(conversation);
    setConversationModalVisible(true);
  };

  const userColumns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80,
    },
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username',
      render: (text, record) => (
        <Space>
          <span>{text}</span>
          {record.is_admin && <Tag color="red">管理员</Tag>}
        </Space>
      ),
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (isActive) => (
        <Badge 
          status={isActive ? 'success' : 'error'} 
          text={isActive ? '活跃' : '禁用'} 
        />
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (time) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Button 
            type="link" 
            icon={<EyeOutlined />}
            onClick={() => showUserDetails(record)}
          >
            详情
          </Button>
          <Button 
            type="link" 
            danger={record.is_active}
            onClick={() => handleToggleUser(record.id)}
          >
            {record.is_active ? '禁用' : '启用'}
          </Button>
        </Space>
      ),
    },
  ];

  const conversationColumns = [
    {
      title: 'ID',
      dataIndex: 'id',
      key: 'id',
      width: 80,
    },
    {
      title: '用户',
      dataIndex: 'user_id',
      key: 'user_id',
    },
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
      ellipsis: true,
    },
    {
      title: '消息数',
      dataIndex: 'message_count',
      key: 'message_count',
      render: (count) => <Tag color="blue">{count} 条</Tag>,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (time) => new Date(time).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Button 
            type="link" 
            icon={<EyeOutlined />}
            onClick={() => showConversationDetails(record)}
          >
            详情
          </Button>
          <Button 
            type="link" 
            danger
            icon={<DeleteOutlined />}
            onClick={() => {
              Modal.confirm({
                title: '确认删除',
                content: '确定要删除这个对话吗？',
                onOk: () => handleDeleteConversation(record.id),
              });
            }}
          >
            删除
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <Layout className="admin-dashboard">
      <Header className="admin-header">
        <Title level={3} style={{ color: '#fff', margin: 0 }}>
          <BarChartOutlined /> 智能客服系统 - 管理后台
        </Title>
      </Header>

      <Content style={{ padding: '24px', background: '#f0f2f5' }}>
        {/* 统计卡片 */}
        <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
          <Col xs={24} sm={12} md={6}>
            <Card>
              <Statistic
                title="总用户数"
                value={stats.total_users}
                prefix={<TeamOutlined />}
                valueStyle={{ color: '#3f8600' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} md={6}>
            <Card>
              <Statistic
                title="活跃用户"
                value={stats.active_users}
                prefix={<UserOutlined />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} md={6}>
            <Card>
              <Statistic
                title="总对话数"
                value={stats.total_conversations}
                prefix={<MessageOutlined />}
                valueStyle={{ color: '#cf1322' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} md={6}>
            <Card>
              <Statistic
                title="知识库数量"
                value={stats.total_knowledge_bases}
                prefix={<DatabaseOutlined />}
                suffix={`个`}
              />
            </Card>
          </Col>
        </Row>

        {/* 知识图谱统计 */}
        <Card 
          title={<span><FileTextOutlined /> 知识图谱统计</span>}
          style={{ marginBottom: 24 }}
          extra={
            <Button 
              icon={<ReloadOutlined />} 
              onClick={loadGraphStatistics}
            >
              刷新
            </Button>
          }
        >
          <Row gutter={[16, 16]}>
            <Col xs={24} sm={8}>
              <Statistic
                title="实体总数"
                value={graphStats.total_entities}
                suffix="个"
              />
            </Col>
            <Col xs={24} sm={8}>
              <Statistic
                title="关系总数"
                value={graphStats.total_relations}
                suffix="条"
              />
            </Col>
            <Col xs={24} sm={8}>
              <div>
                <Text type="secondary">实体类型分布</Text>
                <div style={{ marginTop: 8 }}>
                  {Object.entries(graphStats.entity_types || {}).map(([type, count]) => (
                    <Tag key={type} color="blue" style={{ marginBottom: 4 }}>
                      {type}: {count}
                    </Tag>
                  ))}
                </div>
              </div>
            </Col>
          </Row>
        </Card>

        {/* 功能标签页 */}
        <Card>
          <Tabs defaultActiveKey="users">
            <TabPane tab="用户管理" key="users">
              <div style={{ marginBottom: 16 }}>
                <Button 
                  icon={<ReloadOutlined />}
                  onClick={() => loadUsers(pagination.current, pagination.pageSize)}
                >
                  刷新
                </Button>
              </div>
              <Table
                columns={userColumns}
                dataSource={users}
                rowKey="id"
                loading={loading}
                pagination={{
                  ...pagination,
                  onChange: (page, pageSize) => loadUsers(page, pageSize),
                  showSizeChanger: true,
                  showTotal: (total) => `共 ${total} 条`,
                }}
              />
            </TabPane>

            <TabPane tab="对话管理" key="conversations">
              <div style={{ marginBottom: 16 }}>
                <Button 
                  icon={<ReloadOutlined />}
                  onClick={() => loadConversations(pagination.current, pagination.pageSize)}
                >
                  刷新
                </Button>
              </div>
              <Table
                columns={conversationColumns}
                dataSource={conversations}
                rowKey="id"
                loading={loading}
                pagination={{
                  ...pagination,
                  onChange: (page, pageSize) => loadConversations(page, pageSize),
                  showSizeChanger: true,
                  showTotal: (total) => `共 ${total} 条`,
                }}
              />
            </TabPane>

            <TabPane tab="系统日志" key="logs">
              <div style={{ marginBottom: 16 }}>
                <Button 
                  icon={<ReloadOutlined />}
                  onClick={() => loadLogs(pagination.current, pagination.pageSize)}
                >
                  刷新
                </Button>
              </div>
              <Table
                columns={[
                  {
                    title: '时间',
                    dataIndex: 'timestamp',
                    key: 'timestamp',
                    render: (time) => new Date(time).toLocaleString('zh-CN'),
                  },
                  {
                    title: '级别',
                    dataIndex: 'level',
                    key: 'level',
                    render: (level) => {
                      const colors = {
                        INFO: 'blue',
                        WARNING: 'orange',
                        ERROR: 'red',
                      };
                      return <Tag color={colors[level]}>{level}</Tag>;
                    },
                  },
                  {
                    title: '消息',
                    dataIndex: 'message',
                    key: 'message',
                  },
                ]}
                dataSource={logs}
                rowKey="id"
                loading={loading}
                pagination={{
                  ...pagination,
                  onChange: (page, pageSize) => loadLogs(page, pageSize),
                  showSizeChanger: true,
                  showTotal: (total) => `共 ${total} 条`,
                }}
              />
            </TabPane>
          </Tabs>
        </Card>
      </Content>

      {/* 用户详情模态框 */}
      <Modal
        title="用户详情"
        visible={userModalVisible}
        onCancel={() => setUserModalVisible(false)}
        footer={null}
        width={600}
      >
        {selectedUser && (
          <Descriptions column={2} bordered>
            <Descriptions.Item label="用户ID" span={2}>
              {selectedUser.id}
            </Descriptions.Item>
            <Descriptions.Item label="用户名">
              {selectedUser.username}
            </Descriptions.Item>
            <Descriptions.Item label="邮箱">
              {selectedUser.email}
            </Descriptions.Item>
            <Descriptions.Item label="角色">
              {selectedUser.is_admin ? <Tag color="red">管理员</Tag> : <Tag>普通用户</Tag>}
            </Descriptions.Item>
            <Descriptions.Item label="状态">
              <Badge 
                status={selectedUser.is_active ? 'success' : 'error'} 
                text={selectedUser.is_active ? '活跃' : '禁用'} 
              />
            </Descriptions.Item>
            <Descriptions.Item label="创建时间" span={2}>
              {new Date(selectedUser.created_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
          </Descriptions>
        )}
      </Modal>

      {/* 对话详情模态框 */}
      <Modal
        title="对话详情"
        visible={conversationModalVisible}
        onCancel={() => setConversationModalVisible(false)}
        footer={null}
        width={800}
      >
        {selectedConversation && (
          <Descriptions column={1} bordered>
            <Descriptions.Item label="对话ID">
              {selectedConversation.id}
            </Descriptions.Item>
            <Descriptions.Item label="标题">
              {selectedConversation.title}
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {new Date(selectedConversation.created_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
            <Descriptions.Item label="更新时间">
              {new Date(selectedConversation.updated_at).toLocaleString('zh-CN')}
            </Descriptions.Item>
          </Descriptions>
        )}
      </Modal>
    </Layout>
  );
};

export default AdminDashboard;