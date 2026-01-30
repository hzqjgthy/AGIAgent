import React, { useState, useEffect } from 'react';
import {
  Layout,
  Card,
  Row,
  Col,
  Statistic,
  Progress,
  Typography,
  Space,
  Button,
  Table,
  Tag,
  Empty
} from 'antd';
import {
  FileTextOutlined,
  MessageOutlined,
  RobotOutlined,
  NodeIndexOutlined,
  ReloadOutlined,
  LogoutOutlined,
  HomeOutlined,
  FolderOpenOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { chatAPI, documentAPI } from '../services/api';
import type { DashboardPageProps, Document, Conversation } from '../types';

const { Content } = Layout;
const { Title, Text } = Typography;

const DashboardPage: React.FC<DashboardPageProps> = ({ user, onLogout }) => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState({
    totalDocuments: 0,
    totalConversations: 0,
    totalMessages: 0,
    processingDocuments: 0
  });
  const [recentDocuments, setRecentDocuments] = useState<Document[]>([]);
  const [recentConversations, setRecentConversations] = useState<Conversation[]>([]);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    setLoading(true);
    try {
      // 并行加载数据
      const [docsRes, convsRes] = await Promise.all([
        documentAPI.getDocuments({ limit: 10 }),
        chatAPI.getConversations({ limit: 10 })
      ]);

      const docs = docsRes.data;
      const convs = convsRes.data;

      setRecentDocuments(docs);
      setRecentConversations(convs);

      // 计算统计数据
      const totalMessages = convs.reduce((sum: number, conv: any) => {
        return sum + (conv.message_count || 0);
      }, 0);

      setStats({
        totalDocuments: docs.length,
        totalConversations: convs.length,
        totalMessages,
        processingDocuments: docs.filter((d: Document) => d.status === 'processing').length
      });
    } catch (error: any) {
      console.error('加载数据失败:', error);
    } finally {
      setLoading(false);
    }
  };

  const documentColumns = [
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename',
      render: (text: string) => (
        <Space>
          <FileTextOutlined />
          <Text ellipsis style={{ maxWidth: 200 }}>{text}</Text>
        </Space>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const colorMap: Record<string, string> = {
          completed: 'success',
          processing: 'processing',
          pending: 'warning',
          failed: 'error'
        };
        const textMap: Record<string, string> = {
          completed: '已完成',
          processing: '处理中',
          pending: '待处理',
          failed: '失败'
        };
        return <Tag color={colorMap[status]}>{textMap[status]}</Tag>;
      }
    },
    {
      title: '块数',
      dataIndex: 'chunk_count',
      key: 'chunk_count',
      render: (count: number) => count || 0
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => new Date(date).toLocaleDateString()
    }
  ];

  const conversationColumns = [
    {
      title: '对话标题',
      dataIndex: 'title',
      key: 'title',
      render: (text: string) => (
        <Space>
          <MessageOutlined />
          <Text ellipsis style={{ maxWidth: 200 }}>{text}</Text>
        </Space>
      )
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const colorMap: Record<string, string> = {
          active: 'blue',
          archived: 'default',
          closed: 'default'
        };
        const textMap: Record<string, string> = {
          active: '活跃',
          archived: '已归档',
          closed: '已关闭'
        };
        return <Tag color={colorMap[status]}>{textMap[status]}</Tag>;
      }
    },
    {
      title: '消息数',
      dataIndex: 'message_count',
      key: 'message_count',
      render: (count: number) => count || 0
    },
    {
      title: '更新时间',
      dataIndex: 'updated_at',
      key: 'updated_at',
      render: (date: string) => new Date(date).toLocaleDateString()
    }
  ];

  return (
    <Content style={{ background: '#f0f2f5', minHeight: '100vh' }}>
      {/* 顶部导航栏 */}
      <div style={{
        background: '#001529',
        padding: '0 24px',
        height: 64,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginBottom: 24
      }}>
        <div style={{ color: 'white', fontSize: 20, fontWeight: 600 }}>
          🤖 智能客服系统
        </div>
        <Space>
          <Button
            type="text"
            icon={<HomeOutlined />}
            onClick={() => navigate('/chat')}
            style={{ color: 'rgba(255,255,255,0.85)' }}
          >
            对话
          </Button>
          <Button
            type="text"
            icon={<FolderOpenOutlined />}
            onClick={() => navigate('/documents')}
            style={{ color: 'rgba(255,255,255,0.85)' }}
          >
            文档
          </Button>
          <Button
            type="text"
            danger
            icon={<LogoutOutlined />}
            onClick={onLogout}
            style={{ color: 'rgba(255,255,255,0.85)' }}
          >
            退出
          </Button>
        </Space>
      </div>

      <div style={{ padding: '0 24px', paddingBottom: 24 }}>
        <div style={{ marginBottom: 24 }}>
          <Title level={2}>仪表板</Title>
          <Text type="secondary">欢迎使用智能客服系统管理系统</Text>
        </div>

        {/* 统计卡片 */}
        <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
          <Col xs={24} sm={12} lg={6}>
            <Card>
              <Statistic
                title="总文档数"
                value={stats.totalDocuments}
                prefix={<FileTextOutlined />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} lg={6}>
            <Card>
              <Statistic
                title="总对话数"
                value={stats.totalConversations}
                prefix={<MessageOutlined />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} lg={6}>
            <Card>
              <Statistic
                title="总消息数"
                value={stats.totalMessages}
                prefix={<RobotOutlined />}
                valueStyle={{ color: '#722ed1' }}
              />
            </Card>
          </Col>
          <Col xs={24} sm={12} lg={6}>
            <Card>
              <Statistic
                title="处理中文档"
                value={stats.processingDocuments}
                prefix={<NodeIndexOutlined />}
                valueStyle={{ color: '#faad14' }}
              />
              {stats.processingDocuments > 0 && (
                <Progress
                  percent={50}
                  status="active"
                  size="small"
                  style={{ marginTop: 8 }}
                />
              )}
            </Card>
          </Col>
        </Row>

        {/* 最近文档 */}
        <Card
          title="最近上传的文档"
          style={{ marginBottom: 24 }}
          extra={
            <Button
              icon={<ReloadOutlined />}
              onClick={loadDashboardData}
              loading={loading}
            >
              刷新
            </Button>
          }
        >
          {recentDocuments.length > 0 ? (
            <Table
              dataSource={recentDocuments}
              columns={documentColumns}
              rowKey="id"
              pagination={false}
              size="small"
            />
          ) : (
            <Empty description="暂无文档" />
          )}
        </Card>

        {/* 最近对话 */}
        <Card
          title="最近的对话"
          extra={
            <Button
              icon={<ReloadOutlined />}
              onClick={loadDashboardData}
              loading={loading}
            >
              刷新
            </Button>
          }
        >
          {recentConversations.length > 0 ? (
            <Table
              dataSource={recentConversations}
              columns={conversationColumns}
              rowKey="id"
              pagination={false}
              size="small"
            />
          ) : (
            <Empty description="暂无对话" />
          )}
        </Card>
      </div>
    </Content>
  );
};

export default DashboardPage;