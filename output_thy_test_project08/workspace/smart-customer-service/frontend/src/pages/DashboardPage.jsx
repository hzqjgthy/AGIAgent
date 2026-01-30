import React, { useState, useEffect } from 'react'
import {
  Card,
  Row,
  Col,
  Statistic,
  Table,
  Tag,
  Progress,
  Spin
} from 'antd'
import {
  MessageOutlined,
  FileTextOutlined,
  RobotOutlined,
  TrophyOutlined,
  RiseOutlined,
  FallOutlined
} from '@ant-design/icons'
import { chatApi } from '../services/chatApi'
import { knowledgeApi } from '../services/knowledgeApi'

const DashboardPage = () => {
  const [conversations, setConversations] = useState([])
  const [stats, setStats] = useState(null)
  const [graphStats, setGraphStats] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchDashboardData()
  }, [])

  const fetchDashboardData = async () => {
    setLoading(true)
    try {
      const [convData, kbStats, graphData] = await Promise.all([
        chatApi.getConversations(),
        knowledgeApi.getStats(),
        knowledgeApi.getGraphStats()
      ])
      
      setConversations(convData.slice(0, 5))
      setStats(kbStats)
      setGraphStats(graphData)
    } catch (error) {
      console.error('获取仪表盘数据失败:', error)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '100px 0' }}>
        <Spin size='large' />
      </div>
    )
  }

  const entityTypes = graphStats?.entity_types?.[0] || {}
  const relationTypes = graphStats?.relation_types?.[0] || {}

  const conversationColumns = [
    {
      title: '对话标题',
      dataIndex: 'title',
      key: 'title',
      ellipsis: true
    },
    {
      title: '消息数',
      dataIndex: 'message_count',
      key: 'message_count',
      render: (count) => <Tag color='blue'>{count} 条</Tag>
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => {
        const config = {
          active: { color: 'green', text: '进行中' },
          closed: { color: 'default', text: '已关闭' },
          archived: { color: 'orange', text: '已归档' }
        }
        const { color, text } = config[status] || config.active
        return <Tag color={color}>{text}</Tag>
      }
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date) => new Date(date).toLocaleString()
    }
  ]

  return (
    <div>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title='总对话数'
              value={conversations.length}
              prefix={<MessageOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title='知识文档数'
              value={stats?.total_documents || 0}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title='知识块总数'
              value={stats?.total_chunks || 0}
              prefix={<RobotOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title='知识图谱实体'
              value={entityTypes.count || 0}
              prefix={<TrophyOutlined />}
              valueStyle={{ color: '#fa8c16' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={12}>
          <Card title='最近对话' extra={<a href='/chat'>查看全部</a>}>
            <Table
              columns={conversationColumns}
              dataSource={conversations}
              rowKey='id'
              pagination={false}
              size='small'
            />
          </Card>
        </Col>
        
        <Col span={12}>
          <Card title='知识图谱统计'>
            <Row gutter={16}>
              <Col span={12}>
                <div style={{ marginBottom: 16 }}>
                  <div style={{ marginBottom: 8, color: '#666' }}>实体总数</div>
                  <Statistic
                    value={entityTypes.count || 0}
                    suffix='个'
                    valueStyle={{ fontSize: 24 }}
                  />
                </div>
              </Col>
              <Col span={12}>
                <div style={{ marginBottom: 16 }}>
                  <div style={{ marginBottom: 8, color: '#666' }}>关系总数</div>
                  <Statistic
                    value={relationTypes.count || 0}
                    suffix='条'
                    valueStyle={{ fontSize: 24 }}
                  />
                </div>
              </Col>
            </Row>
            
            <div style={{ marginTop: 16 }}>
              <div style={{ marginBottom: 8, color: '#666' }}>文档处理进度</div>
              <Progress
                percent={stats ? Math.round((stats.completed_documents / stats.total_documents) * 100) : 0}
                status='active'
                strokeColor={{
                  '0%': '#108ee9',
                  '100%': '#87d068'
                }}
              />
              <div style={{ marginTop: 8, fontSize: 12, color: '#999' }}>
                已完成 {stats?.completed_documents || 0} / {stats?.total_documents || 0}
              </div>
            </div>
          </Card>
        </Col>
      </Row>

      <Row gutter={16}>
        <Col span={24}>
          <Card title='系统状态'>
            <Row gutter={16}>
              <Col span={8}>
                <Card size='small' style={{ background: '#f0f5ff' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <div style={{
                      width: 48,
                      height: 48,
                      borderRadius: '50%',
                      background: '#1890ff',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: '#fff'
                    }}>
                      <MessageOutlined style={{ fontSize: 20 }} />
                    </div>
                    <div>
                      <div style={{ fontWeight: 'bold', marginBottom: 4 }}>对话服务</div>
                      <Tag color='green' icon={<RiseOutlined />}>正常运行</Tag>
                    </div>
                  </div>
                </Card>
              </Col>
              
              <Col span={8}>
                <Card size='small' style={{ background: '#f6ffed' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <div style={{
                      width: 48,
                      height: 48,
                      borderRadius: '50%',
                      background: '#52c41a',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: '#fff'
                    }}>
                      <FileTextOutlined style={{ fontSize: 20 }} />
                    </div>
                    <div>
                      <div style={{ fontWeight: 'bold', marginBottom: 4 }}>知识库服务</div>
                      <Tag color='green' icon={<RiseOutlined />}>正常运行</Tag>
                    </div>
                  </div>
                </Card>
              </Col>
              
              <Col span={8}>
                <Card size='small' style={{ background: '#fff7e6' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <div style={{
                      width: 48,
                      height: 48,
                      borderRadius: '50%',
                      background: '#fa8c16',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: '#fff'
                    }}>
                      <RobotOutlined style={{ fontSize: 20 }} />
                    </div>
                    <div>
                      <div style={{ fontWeight: 'bold', marginBottom: 4 }}>图谱服务</div>
                      <Tag color='green' icon={<RiseOutlined />}>正常运行</Tag>
                    </div>
                  </div>
                </Card>
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>
    </div>
  )
}

export default DashboardPage