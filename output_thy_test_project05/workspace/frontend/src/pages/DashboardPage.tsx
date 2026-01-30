import React, { useState, useEffect } from 'react'
import { Card, Row, Col, Statistic, Progress, Spin } from 'antd'
import { ArrowUpOutlined, ArrowDownOutlined, MessageOutlined, UserOutlined, ClockCircleOutlined, TrophyOutlined } from '@ant-design/icons'
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { analyticsAPI } from '../services/api'

const DashboardPage: React.FC = () => {
  const [loading, setLoading] = useState(true)
  const [dashboardData, setDashboardData] = useState<any>(null)
  const [trends, setTrends] = useState<any>(null)
  const [intents, setIntents] = useState<any>(null)
  const [satisfaction, setSatisfaction] = useState<any>(null)

  useEffect(() => {
    fetchDashboardData()
  }, [])

  const fetchDashboardData = async () => {
    setLoading(true)
    try {
      const [dashData, trendsData, intentsData, satisfactionData] = await Promise.all([
        analyticsAPI.getDashboard(),
        analyticsAPI.getTrends(),
        analyticsAPI.getIntents(),
        analyticsAPI.getSatisfaction(),
      ])
      setDashboardData(dashData)
      setTrends(trendsData)
      setIntents(intentsData)
      setSatisfaction(satisfactionData)
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen">
        <Spin size="large" />
      </div>
    )
  }

  const COLORS = ['#1890ff', '#52c41a', '#faad14', '#f5222d', '#722ed1', '#13c2c2']

  const intentData = intents ? Object.entries(intents).map(([key, value]) => ({
    name: key,
    value: value,
  })) : []

  const satisfactionData = satisfaction?.distribution ? Object.entries(satisfaction.distribution).map(([key, value]) => ({
    name: key.replace('_', ' '),
    value: value,
  })) : []

  return (
    <div className="p-6 space-y-6">
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-white mb-2">数据仪表板</h1>
        <p className="text-white/70">智能客服系统实时监控与分析</p>
      </div>

      {/* 关键指标卡片 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <Card className="glass-card">
            <Statistic
              title={<span className="text-white/80">总对话数</span>}
              value={dashboardData?.total_conversations || 0}
              suffix={<span className="text-white/60">次</span>}
              valueStyle={{ color: '#fff' }}
              prefix={<MessageOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="glass-card">
            <Statistic
              title={<span className="text-white/80">活跃用户</span>}
              value={dashboardData?.active_users || 0}
              suffix={<span className="text-white/60">人</span>}
              valueStyle={{ color: '#fff' }}
              prefix={<UserOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="glass-card">
            <Statistic
              title={<span className="text-white/80">平均响应时间</span>}
              value={dashboardData?.avg_response_time || 0}
              suffix={<span className="text-white/60">秒</span>}
              valueStyle={{ color: '#fff' }}
              prefix={<ClockCircleOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card className="glass-card">
            <Statistic
              title={<span className="text-white/80">满意度率</span>}
              value={((dashboardData?.satisfaction_rate || 0) * 100).toFixed(0)}
              suffix={<span className="text-white/60">%</span>}
              valueStyle={{ color: '#fff' }}
              prefix={<TrophyOutlined />}
            />
          </Card>
        </Col>
      </Row>

      {/* RAG 和 GraphRAG 使用率 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} md={12}>
          <Card className="glass-card" title={<span className="text-white">RAG 使用率</span>}>
            <Progress 
              type="circle" 
              percent={((dashboardData?.rag_usage || 0) * 100).toFixed(0)} 
              strokeColor="#1890ff"
            />
          </Card>
        </Col>
        <Col xs={24} md={12}>
          <Card className="glass-card" title={<span className="text-white">GraphRAG 使用率</span>}>
            <Progress 
              type="circle" 
              percent={((dashboardData?.graphrag_usage || 0) * 100).toFixed(0)} 
              strokeColor="#722ed1"
            />
          </Card>
        </Col>
      </Row>

      {/* 对话趋势图 */}
      <Card className="glass-card" title={<span className="text-white">对话趋势</span>}>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={trends?.dates?.map((date: string, index: number) => ({
            date,
            对话数: trends?.counts?.[index] || 0,
            RAG使用: trends?.rag_used?.[index] || 0,
            GraphRAG使用: trends?.graphrag_used?.[index] || 0,
          }))}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
            <XAxis dataKey="date" stroke="#fff" />
            <YAxis stroke="#fff" />
            <Tooltip 
              contentStyle={{ backgroundColor: 'rgba(0,0,0,0.8)', borderRadius: '8px' }}
              labelStyle={{ color: '#fff' }}
            />
            <Legend />
            <Line type="monotone" dataKey="对话数" stroke="#1890ff" strokeWidth={2} />
            <Line type="monotone" dataKey="RAG使用" stroke="#52c41a" strokeWidth={2} />
            <Line type="monotone" dataKey="GraphRAG使用" stroke="#722ed1" strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </Card>

      {/* 意图分布和满意度 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card className="glass-card" title={<span className="text-white">意图分布</span>}>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={intentData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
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
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={satisfactionData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis dataKey="name" stroke="#fff" />
                <YAxis stroke="#fff" />
                <Tooltip />
                <Bar dataKey="value" fill="#52c41a" />
              </BarChart>
            </ResponsiveContainer>
          </Card>
        </Col>
      </Row>

      {/* 最近反馈 */}
      <Card className="glass-card" title={<span className="text-white">最近用户反馈</span>}>
        <div className="space-y-3">
          {satisfaction?.recent_feedback?.map((feedback: any, index: number) => (
            <div key={index} className="bg-white/10 p-3 rounded-lg">
              <div className="flex items-center justify-between mb-2">
                <span className="text-white font-medium">用户评分</span>
                <div className="flex">
                  {[...Array(5)].map((_, i) => (
                    <span key={i} className={i < feedback.score ? 'text-yellow-400' : 'text-gray-500'}>
                      ★
                    </span>
                  ))}
                </div>
              </div>
              <p className="text-white/70">{feedback.comment}</p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  )
}

export default DashboardPage