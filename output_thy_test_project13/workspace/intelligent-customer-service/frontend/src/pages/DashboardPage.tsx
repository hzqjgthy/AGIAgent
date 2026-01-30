import { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Table, Tag, Progress, List, Avatar } from 'antd';
import {
  UserOutlined,
  FileTextOutlined,
  MessageOutlined,
  CustomerServiceOutlined,
  RiseOutlined,
  ArrowUpOutlined,
  ArrowDownOutlined,
} from '@ant-design/icons';
import { analyticsAPI } from '../services/api';

const DashboardPage = () => {
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    totalUsers: 0,
    totalDocuments: 0,
    totalConversations: 0,
    totalTickets: 0,
  });

  useEffect(() => {
    fetchDashboardData();
  }, []);

  const fetchDashboardData = async () => {
    try {
      const response = await analyticsAPI.getDashboardStats();
      setStats(response.data);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
    } finally {
      setLoading(false);
    }
  };

  const statCards = [
    {
      title: '总用户数',
      value: stats.totalUsers,
      icon: <UserOutlined style={{ fontSize: 24, color: '#1890ff' }} />,
      color: '#1890ff',
      trend: '+12%',
      trendUp: true,
    },
    {
      title: '文档数量',
      value: stats.totalDocuments,
      icon: <FileTextOutlined style={{ fontSize: 24, color: '#52c41a' }} />,
      color: '#52c41a',
      trend: '+8%',
      trendUp: true,
    },
    {
      title: '对话次数',
      value: stats.totalConversations,
      icon: <MessageOutlined style={{ fontSize: 24, color: '#722ed1' }} />,
      color: '#722ed1',
      trend: '+23%',
      trendUp: true,
    },
    {
      title: '工单数量',
      value: stats.totalTickets,
      icon: <CustomerServiceOutlined style={{ fontSize: 24, color: '#fa8c16' }} />,
      color: '#fa8c16',
      trend: '-5%',
      trendUp: false,
    },
  ];

  const recentActivities = [
    { id: 1, user: '张三', action: '上传了新文档', target: '产品手册.pdf', time: '5分钟前', type: 'upload' },
    { id: 2, user: '李四', action: '创建了工单', target: '订单问题', time: '15分钟前', type: 'ticket' },
    { id: 3, user: '王五', action: '更新了知识库', target: 'FAQ知识库', time: '1小时前', type: 'update' },
    { id: 4, user: '赵六', action: '完成对话', target: '咨询问题', time: '2小时前', type: 'chat' },
  ];

  const ticketColumns = [
    { title: '工单编号', dataIndex: 'id', key: 'id' },
    { title: '标题', dataIndex: 'title', key: 'title' },
    { title: '状态', dataIndex: 'status', key: 'status', render: (status: string) => {
      const statusMap: any = { open: '打开', in_progress: '进行中', closed: '已关闭' };
      const colorMap: any = { open: 'red', in_progress: 'blue', closed: 'green' };
      return <Tag color={colorMap[status]}>{statusMap[status]}</Tag>;
    }},
    { title: '优先级', dataIndex: 'priority', key: 'priority', render: (priority: string) => {
      const colorMap: any = { low: 'gray', medium: 'orange', high: 'red' };
      return <Tag color={colorMap[priority]}>{priority.toUpperCase()}</Tag>;
    }},
  ];

  const recentTickets = [
    { id: 'TK001', title: '支付失败问题', status: 'open', priority: 'high' },
    { id: 'TK002', title: '产品咨询', status: 'in_progress', priority: 'medium' },
    { id: 'TK003', title: '账号无法登录', status: 'open', priority: 'high' },
    { id: 'TK004', title: '退款申请', status: 'closed', priority: 'low' },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-800">仪表盘</h1>
        <p className="text-gray-600">系统概览和关键指标</p>
      </div>

      {/* 统计卡片 */}
      <Row gutter={[16, 16]}>
        {statCards.map((stat, index) => (
          <Col xs={24} sm={12} lg={6} key={index}>
            <Card className="hover:shadow-lg transition-shadow">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-500 text-sm mb-1">{stat.title}</p>
                  <Statistic 
                    value={stat.value} 
                    valueStyle={{ fontSize: 28, fontWeight: 'bold', color: stat.color }}
                  />
                  <div className="flex items-center mt-2 text-sm">
                    {stat.trendUp ? (
                      <ArrowUpOutlined className="text-green-500 mr-1" />
                    ) : (
                      <ArrowDownOutlined className="text-red-500 mr-1" />
                    )}
                    <span className={stat.trendUp ? 'text-green-500' : 'text-red-500'}>
                      {stat.trend}
                    </span>
                    <span className="text-gray-400 ml-1">vs 上月</span>
                  </div>
                </div>
                <div className="w-14 h-14 rounded-full flex items-center justify-center bg-gray-50">
                  {stat.icon}
                </div>
              </div>
            </Card>
          </Col>
        ))}
      </Row>

      {/* 系统性能 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="系统性能" extra={<RiseOutlined />}>
            <div className="space-y-4">
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-gray-600">RAG 检索准确率</span>
                  <span className="font-medium">92%</span>
                </div>
                <Progress percent={92} strokeColor="#1890ff" />
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-gray-600">GraphRAG 推理准确率</span>
                  <span className="font-medium">88%</span>
                </div>
                <Progress percent={88} strokeColor="#52c41a" />
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-gray-600">响应时间</span>
                  <span className="font-medium">1.2s</span>
                </div>
                <Progress percent={85} strokeColor="#722ed1" />
              </div>
            </div>
          </Card>
        </Col>

        <Col xs={24} lg={12}>
          <Card title="知识库分布" extra={<FileTextOutlined />}>
            <div className="space-y-4">
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-gray-600">产品文档</span>
                  <span className="font-medium">45%</span>
                </div>
                <Progress percent={45} strokeColor="#1890ff" />
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-gray-600">FAQ</span>
                  <span className="font-medium">30%</span>
                </div>
                <Progress percent={30} strokeColor="#52c41a" />
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-gray-600">技术文档</span>
                  <span className="font-medium">25%</span>
                </div>
                <Progress percent={25} strokeColor="#fa8c16" />
              </div>
            </div>
          </Card>
        </Col>
      </Row>

      {/* 最近活动和工单 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="最近活动" extra={<MessageOutlined />}>
            <List
              dataSource={recentActivities}
              renderItem={(item) => (
                <List.Item>
                  <List.Item.Meta
                    avatar={<Avatar icon={<UserOutlined />} />}
                    title={
                      <span>
                        <span className="font-medium">{item.user}</span>
                        <span className="text-gray-500 mx-2">{item.action}</span>
                        <span className="text-blue-600">{item.target}</span>
                      </span>
                    }
                    description={item.time}
                  />
                </List.Item>
              )}
            />
          </Card>
        </Col>

        <Col xs={24} lg={12}>
          <Card title="最近工单" extra={<CustomerServiceOutlined />}>
            <Table
              columns={ticketColumns}
              dataSource={recentTickets}
              pagination={false}
              size="small"
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default DashboardPage;