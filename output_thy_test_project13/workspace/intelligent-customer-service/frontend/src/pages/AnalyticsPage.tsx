import { useState, useEffect } from 'react';
import {
  Card,
  Row,
  Col,
  Statistic,
  Table,
  Select,
  DatePicker,
  Button,
  Space,
  Typography,
  Progress,
  Tag,
} from 'antd';
import {
  ArrowUpOutlined,
  ArrowDownOutlined,
  RiseOutlined,
  FallOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { analyticsAPI } from '../services/api';
import type { DashboardStats } from '../types';

const { RangePicker } = DatePicker;
const { Option } = Select;
const { Title, Text } = Typography;

interface QueryStat {
  date: string;
  count: number;
  avg_response_time: number;
  success_rate: number;
}

interface TopDocument {
  id: string;
  title: string;
  query_count: number;
  avg_relevance: number;
}

const AnalyticsPage = () => {
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [queryStats, setQueryStats] = useState<QueryStat[]>([]);
  const [topDocuments, setTopDocuments] = useState<TopDocument[]>([]);
  const [timeRange, setTimeRange] = useState('7d');

  useEffect(() => {
    fetchAnalytics();
  }, [timeRange]);

  const fetchAnalytics = async () => {
    setLoading(true);
    try {
      const [statsRes, queryRes, docsRes] = await Promise.all([
        analyticsAPI.getDashboardStats(),
        analyticsAPI.getQueryStats({ timeRange }),
        analyticsAPI.getTopDocuments({ limit: 10 }),
      ]);

      setStats(statsRes.data);
      setQueryStats(queryRes.data);
      setTopDocuments(docsRes.data);
    } catch (error) {
      console.error('Failed to fetch analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  const queryColumns: ColumnsType<QueryStat> = [
    {
      title: '日期',
      dataIndex: 'date',
      key: 'date',
      render: (date: string) => new Date(date).toLocaleDateString(),
    },
    {
      title: '查询次数',
      dataIndex: 'count',
      key: 'count',
      render: (count: number) => <Tag color="blue">{count}</Tag>,
    },
    {
      title: '平均响应时间',
      dataIndex: 'avg_response_time',
      key: 'avg_response_time',
      render: (time: number) => `${time.toFixed(2)}s`,
    },
    {
      title: '成功率',
      dataIndex: 'success_rate',
      key: 'success_rate',
      render: (rate: number) => (
        <Progress
          percent={(rate * 100).toFixed(2) as any}
          size="small"
          status={rate > 0.8 ? 'success' : rate > 0.5 ? 'normal' : 'exception'}
        />
      ),
    },
  ];

  const documentColumns: ColumnsType<TopDocument> = [
    {
      title: '文档标题',
      dataIndex: 'title',
      key: 'title',
      ellipsis: true,
    },
    {
      title: '被引用次数',
      dataIndex: 'query_count',
      key: 'query_count',
      render: (count: number) => <Tag color="purple">{count}</Tag>,
      sorter: (a, b) => a.query_count - b.query_count,
    },
    {
      title: '平均相关性',
      dataIndex: 'avg_relevance',
      key: 'avg_relevance',
      render: (relevance: number) => (
        <Progress
          percent={(relevance * 100).toFixed(2) as any}
          size="small"
          status="active"
        />
      ),
      sorter: (a, b) => a.avg_relevance - b.avg_relevance,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <Title level={2} className="mb-0">数据分析</Title>
          <Text type="secondary">监控系统性能和用户行为</Text>
        </div>
        <Space>
          <Select
            value={timeRange}
            onChange={setTimeRange}
            style={{ width: 120 }}
          >
            <Option value="7d">最近7天</Option>
            <Option value="30d">最近30天</Option>
            <Option value="90d">最近90天</Option>
          </Select>
          <RangePicker />
          <Button type="primary" onClick={fetchAnalytics} loading={loading}>
            刷新
          </Button>
        </Space>
      </div>

      {/* 核心指标 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="总查询数"
              value={stats?.total_queries || 0}
              prefix={<RiseOutlined />}
              valueStyle={{ color: '#1890ff' }}
              suffix={
                <Text type="secondary" style={{ fontSize: 14 }}>
                  <ArrowUpOutlined /> 12.5%
                </Text>
              }
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="活跃用户"
              value={stats?.active_users || 0}
              prefix={<RiseOutlined />}
              valueStyle={{ color: '#52c41a' }}
              suffix={
                <Text type="secondary" style={{ fontSize: 14 }}>
                  <ArrowUpOutlined /> 8.3%
                </Text>
              }
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="平均响应时间"
              value={stats?.avg_response_time || 0}
              suffix="s"
              valueStyle={{ color: '#faad14' }}
              prefix={
                <Text type="secondary" style={{ fontSize: 14 }}>
                  <ArrowDownOutlined /> 5.2%
                </Text>
              }
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="准确率"
              value={((stats?.accuracy || 0) * 100).toFixed(1)}
              suffix="%"
              valueStyle={{ color: '#722ed1' }}
              prefix={
                <Text type="secondary" style={{ fontSize: 14 }}>
                  <ArrowUpOutlined /> 2.1%
                </Text>
              }
            />
          </Card>
        </Col>
      </Row>

      {/* RAG 和 GraphRAG 性能 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="RAG 检索性能" extra={<Tag color="blue">向量搜索</Tag>}>
            <Space direction="vertical" size="large" style={{ width: '100%' }}>
              <div>
                <div className="flex justify-between mb-2">
                  <Text>检索准确率</Text>
                  <Text strong>{((stats?.rag_accuracy || 0) * 100).toFixed(1)}%</Text>
                </div>
                <Progress
                  percent={((stats?.rag_accuracy || 0) * 100)}
                  status="active"
                  strokeColor={{
                    '0%': '#108ee9',
                    '100%': '#87d068',
                  }}
                />
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <Text>平均检索时间</Text>
                  <Text strong>{(stats?.rag_avg_time || 0).toFixed(2)}s</Text>
                </div>
                <Progress
                  percent={(1 - (stats?.rag_avg_time || 0)) * 100}
                  status="active"
                  strokeColor={{
                    '0%': '#ff7a45',
                    '100%': '#ffc53d',
                  }}
                />
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <Text>向量索引覆盖率</Text>
                  <Text strong>95.8%</Text>
                </div>
                <Progress percent={95.8} strokeColor="#52c41a" />
              </div>
            </Space>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="GraphRAG 推理性能" extra={<Tag color="purple">知识图谱</Tag>}>
            <Space direction="vertical" size="large" style={{ width: '100%' }}>
              <div>
                <div className="flex justify-between mb-2">
                  <Text>推理准确率</Text>
                  <Text strong>{((stats?.graph_accuracy || 0) * 100).toFixed(1)}%</Text>
                </div>
                <Progress
                  percent={((stats?.graph_accuracy || 0) * 100)}
                  status="active"
                  strokeColor={{
                    '0%': '#722ed1',
                    '100%': '#eb2f96',
                  }}
                />
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <Text>平均推理时间</Text>
                  <Text strong>{(stats?.graph_avg_time || 0).toFixed(2)}s</Text>
                </div>
                <Progress
                  percent={(1 - (stats?.graph_avg_time || 0)) * 100}
                  status="active"
                  strokeColor={{
                    '0%': '#fa8c16',
                    '100%': '#a0d911',
                  }}
                />
              </div>
              <div>
                <div className="flex justify-between mb-2">
                  <Text>图谱节点数</Text>
                  <Text strong>{stats?.graph_nodes || 0}</Text>
                </div>
                <Progress
                  percent={85.2}
                  status="active"
                  strokeColor="#13c2c2"
                />
              </div>
            </Space>
          </Card>
        </Col>
      </Row>

      {/* 查询统计 */}
      <Card title="查询趋势" extra={<Button type="link">导出报告</Button>}>
        <Table
          columns={queryColumns}
          dataSource={queryStats}
          rowKey="date"
          pagination={{ pageSize: 10 }}
          loading={loading}
        />
      </Card>

      {/* 热门文档 */}
      <Card title="热门文档" extra={<Tag color="orange">Top 10</Tag>}>
        <Table
          columns={documentColumns}
          dataSource={topDocuments}
          rowKey="id"
          pagination={false}
          loading={loading}
        />
      </Card>

      {/* 知识库分布 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="知识库文档分布">
            <Space direction="vertical" style={{ width: '100%' }} size="middle">
              <div>
                <div className="flex justify-between mb-1">
                  <Text>产品文档</Text>
                  <Text>{stats?.docs_by_type?.product || 0}</Text>
                </div>
                <Progress
                  percent={((stats?.docs_by_type?.product || 0) / (stats?.total_documents || 1)) * 100}
                  strokeColor="#1890ff"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <Text>FAQ 文档</Text>
                  <Text>{stats?.docs_by_type?.faq || 0}</Text>
                </div>
                <Progress
                  percent={((stats?.docs_by_type?.faq || 0) / (stats?.total_documents || 1)) * 100}
                  strokeColor="#52c41a"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <Text>技术文档</Text>
                  <Text>{stats?.docs_by_type?.technical || 0}</Text>
                </div>
                <Progress
                  percent={((stats?.docs_by_type?.technical || 0) / (stats?.total_documents || 1)) * 100}
                  strokeColor="#722ed1"
                />
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <Text>政策文档</Text>
                  <Text>{stats?.docs_by_type?.policy || 0}</Text>
                </div>
                <Progress
                  percent={((stats?.docs_by_type?.policy || 0) / (stats?.total_documents || 1)) * 100}
                  strokeColor="#faad14"
                />
              </div>
            </Space>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="用户满意度">
            <Space direction="vertical" size="large" style={{ width: '100%' }}>
              <div className="text-center">
                <Title level={3} style={{ color: '#52c41a', marginBottom: 8 }}>
                  {stats?.satisfaction_score?.toFixed(1) || '0.0'}
                </Title>
                <Text type="secondary">平均评分 (5分制)</Text>
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <Text>非常满意 (5星)</Text>
                  <Text>{stats?.satisfaction_by_rating?.[5] || 0}</Text>
                </div>
                <Progress percent={((stats?.satisfaction_by_rating?.[5] || 0) / (stats?.total_ratings || 1)) * 100} strokeColor="#52c41a" />
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <Text>满意 (4星)</Text>
                  <Text>{stats?.satisfaction_by_rating?.[4] || 0}</Text>
                </div>
                <Progress percent={((stats?.satisfaction_by_rating?.[4] || 0) / (stats?.total_ratings || 1)) * 100} strokeColor="#1890ff" />
              </div>
              <div>
                <div className="flex justify-between mb-1">
                  <Text>一般 (3星)</Text>
                  <Text>{stats?.satisfaction_by_rating?.[3] || 0}</Text>
                </div>
                <Progress percent={((stats?.satisfaction_by_rating?.[3] || 0) / (stats?.total_ratings || 1)) * 100} strokeColor="#faad14" />
              </div>
            </Space>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default AnalyticsPage;