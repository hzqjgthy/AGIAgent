import React, { useState, useEffect } from 'react'
import { Card, Row, Col, DatePicker, Select, Button, Spin, Table, Tag, Progress } from 'antd'
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, AreaChart, Area } from 'recharts'
import { ReloadOutlined, DownloadOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { analyticsAPI } from '../services/api'

const { RangePicker } = DatePicker
const { Option } = Select

const AnalyticsPage: React.FC = () => {
  const [loading, setLoading] = useState(false)
  const [trends, setTrends] = useState<any>(null)
  const [intents, setIntents] = useState<any>(null)
  const [satisfaction, setSatisfaction] = useState<any>(null)
  const [performance, setPerformance] = useState<any>(null)
  const [dateRange, setDateRange] = useState<[dayjs.Dayjs, dayjs.Dayjs]>([
    dayjs().subtract(30, 'days'),
    dayjs(),
  ])

  useEffect(() => {
    fetchAnalyticsData()
  }, [dateRange])

  const fetchAnalyticsData = async () => {
    setLoading(true)
    try {
      const [trendsData, intentsData, satisfactionData, performanceData] = await Promise.all([
        analyticsAPI.getTrends(),
        analyticsAPI.getIntents(),
        analyticsAPI.getSatisfaction(),
        analyticsAPI.getPerformance(),
      ])
      setTrends(trendsData)
      setIntents(intentsData)
      setSatisfaction(satisfactionData)
      setPerformance(performanceData)
    } catch (error: any) {
      console.error('Failed to fetch analytics:', error)
    } finally {
      setLoading(false)
    }
  }

  const COLORS = ['#1890ff', '#52c41a', '#faad14', '#f5222d', '#722ed1', '#13c2c2']

  const intentData = intents ? Object.entries(intents).map(([key, value]) => ({
    name: key,
    value: value,
  })) : []

  const satisfactionDistribution = satisfaction?.distribution ? Object.entries(satisfaction.distribution).map(([key, value]) => ({
    name: key.replace('_', ' '),
    value: value,
  })) : []

  const performanceData = performance ? {
    响应时间: performance.avg_response_time?.toFixed(2) || '0',
    成功率: `${(performance.success_rate * 100).toFixed(1)}%` || '0%',
    错误率: `${(performance.error_rate * 100).toFixed(1)}%` || '0%',
  } : {}

  const conversationColumns = [
    {
      title: '日期',
      dataIndex: 'date',
      key: 'date',
      render: (date: string) => dayjs(date).format('YYYY-MM-DD'),
    },
    {
      title: '对话数',
      dataIndex: 'count',
      key: 'count',
      render: (count: number) => <Tag color="blue">{count}</Tag>,
    },
    {
      title: 'RAG使用',
      dataIndex: 'rag_used',
      key: 'rag_used',
      render: (used: number) => <Tag color="green">{used}</Tag>,
    },
    {
      title: 'GraphRAG使用',
      dataIndex: 'graphrag_used',
      key: 'graphrag_used',
      render: (used: number) => <Tag color="purple">{used}</Tag>,
    },
  ]

  const conversationData = trends?.dates?.map((date: string, index: number) => ({
    key: index,
    date,
    count: trends?.counts?.[index] || 0,
    rag_used: trends?.rag_used?.[index] || 0,
    graphrag_used: trends?.graphrag_used?.[index] || 0,
  })) || []

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-3xl font-bold text-white mb-2">数据分析中心</h1>
          <p className="text-white/70">深入了解客服系统的运行情况</p>
        </div>
        <Space>
          <RangePicker 
            value={dateRange}
            onChange={(dates) => setDateRange(dates as [dayjs.Dayjs, dayjs.Dayjs])}
            className="bg-white/10"
          />
          <Button icon={<ReloadOutlined />} onClick={fetchAnalyticsData} loading={loading}>
            刷新
          </Button>
          <Button icon={<DownloadOutlined />} type="primary">
            导出报告
          </Button>
        </Space>
      </div>

      {/* 性能指标卡片 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={6}>
          <Card className="glass-card">
            <div className="text-center">
              <div className="text-4xl font-bold text-white mb-2">{performanceData['响应时间']}</div>
              <div className="text-white/60">平均响应时间 (秒)</div>
              <Progress percent={75} strokeColor="#52c41a" showInfo={false} className="mt-3" />
            </div>
          </Card>
        </Col>
        <Col xs={24} sm={6}>
          <Card className="glass-card">
            <div className="text-center">
              <div className="text-4xl font-bold text-white mb-2">{performanceData['成功率']}</div>
              <div className="text-white/60">成功率</div>
              <Progress percent={95} strokeColor="#1890ff" showInfo={false} className="mt-3" />
            </div>
          </Card>
        </Col>
        <Col xs={24} sm={6}>
          <Card className="glass-card">
            <div className="text-center">
              <div className="text-4xl font-bold text-white mb-2">{performanceData['错误率']}</div>
              <div className="text-white/60">错误率</div>
              <Progress percent={5} strokeColor="#f5222d" showInfo={false} className="mt-3" />
            </div>
          </Card>
        </Col>
        <Col xs={24} sm={6}>
          <Card className="glass-card">
            <div className="text-center">
              <div className="text-4xl font-bold text-white mb-2">
                {satisfaction?.average_score?.toFixed(1) || '0.0'}
              </div>
              <div className="text-white/60">平均满意度</div>
              <Progress percent={85} strokeColor="#faad14" showInfo={false} className="mt-3" />
            </div>
          </Card>
        </Col>
      </Row>

      {/* 对话趋势分析 */}
      <Row gutter={[16, 16]}>
        <Col xs={24}>
          <Card className="glass-card" title={<span className="text-white">对话趋势分析</span>}>
            <ResponsiveContainer width="100%" height={300}>
              <AreaChart data={trends?.dates?.map((date: string, index: number) => ({
                date,
                对话数: trends?.counts?.[index] || 0,
                RAG使用: trends?.rag_used?.[index] || 0,
                GraphRAG使用: trends?.graphrag_used?.[index] || 0,
              }))}>
                <defs>
                  <linearGradient id="colorConversations" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#1890ff" stopOpacity={0.8}/>
                    <stop offset="95%" stopColor="#1890ff" stopOpacity={0}/>
                  </linearGradient>
                  <linearGradient id="colorRAG" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#52c41a" stopOpacity={0.8}/>
                    <stop offset="95%" stopColor="#52c41a" stopOpacity={0}/>
                  </linearGradient>
                  <linearGradient id="colorGraphRAG" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#722ed1" stopOpacity={0.8}/>
                    <stop offset="95%" stopColor="#722ed1" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis dataKey="date" stroke="#fff" />
                <YAxis stroke="#fff" />
                <Tooltip 
                  contentStyle={{ backgroundColor: 'rgba(0,0,0,0.8)', borderRadius: '8px' }}
                  labelStyle={{ color: '#fff' }}
                />
                <Legend />
                <Area type="monotone" dataKey="对话数" stroke="#1890ff" fillOpacity={1} fill="url(#colorConversations)" />
                <Area type="monotone" dataKey="RAG使用" stroke="#52c41a" fillOpacity={1} fill="url(#colorRAG)" />
                <Area type="monotone" dataKey="GraphRAG使用" stroke="#722ed1" fillOpacity={1} fill="url(#colorGraphRAG)" />
              </AreaChart>
            </ResponsiveContainer>
          </Card>
        </Col>
      </Row>

      {/* 意图分布和满意度 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card className="glass-card" title={<span className="text-white">用户意图分布</span>}>
            <ResponsiveContainer width="100%" height={350}>
              <PieChart>
                <Pie
                  data={intentData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={100}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {intentData.map((entry: any, index: number) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card className="glass-card" title={<span className="text-white">满意度评分分布</span>}>
            <ResponsiveContainer width="100%" height={350}>
              <BarChart data={satisfactionDistribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis dataKey="name" stroke="#fff" />
                <YAxis stroke="#fff" />
                <Tooltip />
                <Bar dataKey="value" fill="#52c41a" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </Col>
      </Row>

      {/* 详细数据表格 */}
      <Row gutter={[16, 16]}>
        <Col xs={24}>
          <Card className="glass-card" title={<span className="text-white">对话详细数据</span>}>
            <Table
              columns={conversationColumns}
              dataSource={conversationData}
              pagination={{
                pageSize: 10,
                showSizeChanger: true,
                showTotal: (total) => `共 ${total} 条记录`,
              }}
              scroll={{ x: true }}
            />
          </Card>
        </Col>
      </Row>

      {/* 用户反馈分析 */}
      <Row gutter={[16, 16]}>
        <Col xs={24}>
          <Card className="glass-card" title={<span className="text-white">用户反馈分析</span>}>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {satisfaction?.recent_feedback?.map((feedback: any, index: number) => (
                <div key={index} className="bg-white/10 p-4 rounded-lg">
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-white font-medium">评分</span>
                    <div className="flex">
                      {[...Array(5)].map((_, i) => (
                        <span key={i} className={i < feedback.score ? 'text-yellow-400' : 'text-gray-500'}>
                          ★
                        </span>
                      ))}
                    </div>
                  </div>
                  <p className="text-white/70 text-sm mb-2">{feedback.comment}</p>
                  <span className="text-white/50 text-xs">
                    {dayjs(feedback.timestamp).format('YYYY-MM-DD HH:mm:ss')}
                  </span>
                </div>
              ))}
            </div>
          </Card>
        </Col>
      </Row>
    </div>
  )
}

export default AnalyticsPage