import { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Button,
  Modal,
  Form,
  Input,
  Select,
  Tag,
  Space,
  message,
  Descriptions,
  Steps,
  Timeline,
  Row,
  Col,
  Statistic,
  Badge,
  Tooltip,
  Dropdown,
  Progress,
} from 'antd';
import {
  PlusOutlined,
  EyeOutlined,
  EditOutlined,
  DeleteOutlined,
  UserAddOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  ExclamationCircleOutlined,
  MoreOutlined,
} from '@ant-design/icons';
import type { MenuProps } from 'antd';
import { ticketAPI, usersAPI } from '../services/api';
import type { Ticket, User } from '../types';

const { TextArea } = Input;
const { Option } = Select;
const { Step } = Steps;

const TicketPage = () => {
  const [loading, setLoading] = useState(false);
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [users, setUsers] = useState<User[]>([]);
  const [modalVisible, setModalVisible] = useState(false);
  const [detailVisible, setDetailVisible] = useState(false);
  const [selectedTicket, setSelectedTicket] = useState<Ticket | null>(null);
  const [form] = Form.useForm();

  useEffect(() => {
    fetchTickets();
    fetchUsers();
  }, []);

  const fetchTickets = async () => {
    setLoading(true);
    try {
      const response = await ticketAPI.list({ page: 1, page_size: 100 });
      setTickets(response.data.items || []);
    } catch (error) {
      message.error('获取工单列表失败');
    } finally {
      setLoading(false);
    }
  };

  const fetchUsers = async () => {
    try {
      const response = await usersAPI.list({ page: 1, page_size: 100 });
      setUsers(response.data.items || []);
    } catch (error) {
      console.error('Failed to fetch users:', error);
    }
  };

  const handleCreate = () => {
    form.resetFields();
    setModalVisible(true);
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      await ticketAPI.create(values);
      message.success('创建成功');
      setModalVisible(false);
      fetchTickets();
    } catch (error) {
      message.error('创建失败');
    }
  };

  const handleView = (ticket: Ticket) => {
    setSelectedTicket(ticket);
    setDetailVisible(true);
  };

  const handleStatusChange = async (ticketId: string, status: string) => {
    try {
      await ticketAPI.update(ticketId, { status });
      message.success('状态更新成功');
      fetchTickets();
    } catch (error) {
      message.error('状态更新失败');
    }
  };

  const handleAssign = async (ticketId: string, assigneeId: string) => {
    try {
      await ticketAPI.assign(ticketId, { assignee_id: assigneeId });
      message.success('分配成功');
      fetchTickets();
    } catch (error) {
      message.error('分配失败');
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await ticketAPI.delete(id);
      message.success('删除成功');
      fetchTickets();
    } catch (error) {
      message.error('删除失败');
    }
  };

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      OPEN: 'blue',
      ASSIGNED: 'cyan',
      IN_PROGRESS: 'orange',
      RESOLVED: 'lime',
      CLOSED: 'default',
    };
    return colors[status] || 'default';
  };

  const getStatusText = (status: string) => {
    const texts: Record<string, string> = {
      OPEN: '待处理',
      ASSIGNED: '已分配',
      IN_PROGRESS: '处理中',
      RESOLVED: '已解决',
      CLOSED: '已关闭',
    };
    return texts[status] || status;
  };

  const getPriorityColor = (priority: string) => {
    const colors: Record<string, string> = {
      LOW: 'green',
      MEDIUM: 'orange',
      HIGH: 'red',
      URGENT: 'magenta',
    };
    return colors[priority] || 'default';
  };

  const getPriorityText = (priority: string) => {
    const texts: Record<string, string> = {
      LOW: '低',
      MEDIUM: '中',
      HIGH: '高',
      URGENT: '紧急',
    };
    return texts[priority] || priority;
  };

  const getCurrentStep = (status: string) => {
    const steps: Record<string, number> = {
      OPEN: 0,
      ASSIGNED: 1,
      IN_PROGRESS: 2,
      RESOLVED: 3,
      CLOSED: 4,
    };
    return steps[status] || 0;
  };

  const getActionItems = (ticket: Ticket): MenuProps => ({
    items: [
      {
        key: 'view',
        label: '查看详情',
        icon: <EyeOutlined />,
        onClick: () => handleView(ticket),
      },
      {
        key: 'assign',
        label: '分配工单',
        icon: <UserAddOutlined />,
        onClick: () => {
          Modal.confirm({
            title: '分配工单',
            content: (
              <Select
                placeholder="选择处理人"
                style={{ width: '100%' }}
                onChange={(value) => handleAssign(ticket.id, value)}
              >
                {users.filter(u => u.role === 'AGENT').map(user => (
                  <Option key={user.id} value={user.id}>
                    {user.username} ({user.email})
                  </Option>
                ))}
              </Select>
            ),
            okText: '确定',
            cancelText: '取消',
          });
        },
      },
      {
        key: 'status',
        label: '更新状态',
        icon: <CheckCircleOutlined />,
        children: [
          { key: 'OPEN', label: '待处理', onClick: () => handleStatusChange(ticket.id, 'OPEN') },
          { key: 'ASSIGNED', label: '已分配', onClick: () => handleStatusChange(ticket.id, 'ASSIGNED') },
          { key: 'IN_PROGRESS', label: '处理中', onClick: () => handleStatusChange(ticket.id, 'IN_PROGRESS') },
          { key: 'RESOLVED', label: '已解决', onClick: () => handleStatusChange(ticket.id, 'RESOLVED') },
          { key: 'CLOSED', label: '已关闭', onClick: () => handleStatusChange(ticket.id, 'CLOSED') },
        ],
      },
      {
        type: 'divider',
      },
      {
        key: 'delete',
        label: '删除',
        icon: <DeleteOutlined />,
        danger: true,
        onClick: () => Modal.confirm({
          title: '确认删除',
          content: '确定要删除这个工单吗？',
          onOk: () => handleDelete(ticket.id),
        }),
      },
    ],
  });

  const columns = [
    {
      title: '工单ID',
      dataIndex: 'id',
      key: 'id',
      render: (id: string) => <span className="font-mono text-sm">{id.substring(0, 8)}...</span>,
    },
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
      render: (text: string) => <span className="font-medium">{text}</span>,
    },
    {
      title: '优先级',
      dataIndex: 'priority',
      key: 'priority',
      render: (priority: string) => (
        <Tag color={getPriorityColor(priority)} icon={priority === 'URGENT' ? <ExclamationCircleOutlined /> : undefined}>
          {getPriorityText(priority)}
        </Tag>
      ),
      filters: [
        { text: '紧急', value: 'URGENT' },
        { text: '高', value: 'HIGH' },
        { text: '中', value: 'MEDIUM' },
        { text: '低', value: 'LOW' },
      ],
      onFilter: (value: any, record: Ticket) => record.priority === value,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Badge status={getStatusColor(status) as any} text={getStatusText(status)} />
      ),
      filters: [
        { text: '待处理', value: 'OPEN' },
        { text: '已分配', value: 'ASSIGNED' },
        { text: '处理中', value: 'IN_PROGRESS' },
        { text: '已解决', value: 'RESOLVED' },
        { text: '已关闭', value: 'CLOSED' },
      ],
      onFilter: (value: any, record: Ticket) => record.status === value,
    },
    {
      title: '处理人',
      dataIndex: 'assignee_id',
      key: 'assignee_id',
      render: (assigneeId: string) => {
        const user = users.find((u) => u.id === assigneeId);
        return user ? <span>{user.username}</span> : <span className="text-gray-400">未分配</span>;
      },
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => new Date(date).toLocaleString(),
      sorter: (a: Ticket, b: Ticket) => new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: Ticket) => (
        <Dropdown menu={getActionItems(record)} trigger={['click']}>
          <Button type="text" icon={<MoreOutlined />} />
        </Dropdown>
      ),
    },
  ];

  // 统计数据
  const stats = {
    total: tickets.length,
    open: tickets.filter(t => t.status === 'OPEN').length,
    inProgress: tickets.filter(t => t.status === 'IN_PROGRESS').length,
    resolved: tickets.filter(t => t.status === 'RESOLVED' || t.status === 'CLOSED').length,
    urgent: tickets.filter(t => t.priority === 'URGENT').length,
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">工单系统</h1>
          <p className="text-gray-600">管理和跟踪客户工单，提供高效的技术支持</p>
        </div>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate} size="large">
          创建工单
        </Button>
      </div>

      {/* 统计卡片 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={4.8}>
          <Card>
            <Statistic title="总工单" value={stats.total} prefix={<ExclamationCircleOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={4.8}>
          <Card>
            <Statistic title="待处理" value={stats.open} prefix={<ClockCircleOutlined />} valueStyle={{ color: '#faad14' }} />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={4.8}>
          <Card>
            <Statistic title="处理中" value={stats.inProgress} prefix={<ExclamationCircleOutlined />} valueStyle={{ color: '#1890ff' }} />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={4.8}>
          <Card>
            <Statistic title="已解决" value={stats.resolved} prefix={<CheckCircleOutlined />} valueStyle={{ color: '#52c41a' }} />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={4.8}>
          <Card>
            <Statistic title="紧急" value={stats.urgent} prefix={<ExclamationCircleOutlined />} valueStyle={{ color: '#f5222d' }} />
          </Card>
        </Col>
      </Row>

      {/* 工单列表 */}
      <Card>
        <Table
          columns={columns}
          dataSource={tickets}
          rowKey="id"
          loading={loading}
          pagination={{
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 个工单`,
          }}
        />
      </Card>

      {/* 创建工单模态框 */}
      <Modal
        title="创建工单"
        open={modalVisible}
        onOk={handleSubmit}
        onCancel={() => setModalVisible(false)}
        width={600}
        okText="创建"
        cancelText="取消"
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="title"
            label="工单标题"
            rules={[{ required: true, message: '请输入工单标题' }]}
          >
            <Input placeholder="简短描述问题" />
          </Form.Item>

          <Form.Item
            name="description"
            label="问题描述"
            rules={[{ required: true, message: '请详细描述问题' }]}
          >
            <TextArea rows={4} placeholder="详细描述您遇到的问题" />
          </Form.Item>

          <Form.Item
            name="priority"
            label="优先级"
            rules={[{ required: true, message: '请选择优先级' }]}
          >
            <Select placeholder="选择优先级">
              <Option value="LOW">低</Option>
              <Option value="MEDIUM">中</Option>
              <Option value="HIGH">高</Option>
              <Option value="URGENT">紧急</Option>
            </Select>
          </Form.Item>

          <Form.Item
            name="category"
            label="分类"
            rules={[{ required: true, message: '请选择分类' }]}
          >
            <Select placeholder="选择分类">
              <Option value="technical">技术问题</Option>
              <Option value="billing">账单问题</Option>
              <Option value="feature">功能请求</Option>
              <Option value="bug">Bug报告</Option>
              <Option value="other">其他</Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>

      {/* 工单详情模态框 */}
      <Modal
        title="工单详情"
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={null}
        width={800}
      >
        {selectedTicket && (
          <div className="space-y-6">
            {/* 状态流程 */}
            <Card size="small">
              <Steps
                current={getCurrentStep(selectedTicket.status)}
                size="small"
                items={[
                  { title: '待处理', icon: <ClockCircleOutlined /> },
                  { title: '已分配', icon: <UserAddOutlined /> },
                  { title: '处理中', icon: <ExclamationCircleOutlined /> },
                  { title: '已解决', icon: <CheckCircleOutlined /> },
                  { title: '已关闭', icon: <CheckCircleOutlined /> },
                ]}
              />
            </Card>

            {/* 基本信息 */}
            <Descriptions title="基本信息" bordered column={2}>
              <Descriptions.Item label="工单ID">{selectedTicket.id}</Descriptions.Item>
              <Descriptions.Item label="标题">{selectedTicket.title}</Descriptions.Item>
              <Descriptions.Item label="优先级">
                <Tag color={getPriorityColor(selectedTicket.priority)}>
                  {getPriorityText(selectedTicket.priority)}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="状态">
                <Tag color={getStatusColor(selectedTicket.status)}>
                  {getStatusText(selectedTicket.status)}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="分类">{selectedTicket.category}</Descriptions.Item>
              <Descriptions.Item label="创建时间">
                {new Date(selectedTicket.created_at).toLocaleString()}
              </Descriptions.Item>
            </Descriptions>

            {/* 问题描述 */}
            <Card title="问题描述" size="small">
              <p className="whitespace-pre-wrap">{selectedTicket.description}</p>
            </Card>

            {/* 时间线 */}
            <Card title="处理记录" size="small">
              <Timeline
                items={[
                  {
                    color: 'blue',
                    children: (
                      <div>
                        <p className="font-medium">工单创建</p>
                        <p className="text-gray-500 text-sm">{new Date(selectedTicket.created_at).toLocaleString()}</p>
                      </div>
                    ),
                  },
                  ...(selectedTicket.updated_at !== selectedTicket.created_at
                    ? [
                        {
                          color: 'green',
                          children: (
                            <div>
                              <p className="font-medium">最后更新</p>
                              <p className="text-gray-500 text-sm">{new Date(selectedTicket.updated_at).toLocaleString()}</p>
                            </div>
                          ),
                        },
                      ]
                    : []),
                ]}
              />
            </Card>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default TicketPage;