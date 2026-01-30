import React, { useState, useEffect, useRef } from 'react'
import { Card, Row, Col, Input, Button, Modal, Form, Select, message, Spin, Tag, Space, Statistic, Drawer } from 'antd'
import { SearchOutlined, PlusOutlined, NodeIndexOutlined, ApertureOutlined, RadarChartOutlined } from '@ant-design/icons'
import { graphAPI } from '../services/api'

const { TextArea } = Input

interface Entity {
  id: string
  name: string
  type: string
  description?: string
}

interface Relation {
  source: string
  target: string
  relation: string
  weight?: number
}

const KnowledgeGraphPage: React.FC = () => {
  const [loading, setLoading] = useState(false)
  const [entities, setEntities] = useState<Entity[]>([])
  const [relations, setRelations] = useState<Relation[]>([])
  const [stats, setStats] = useState<any>(null)
  const [buildModalVisible, setBuildModalVisible] = useState(false)
  const [entityModalVisible, setEntityModalVisible] = useState(false)
  const [relationModalVisible, setRelationModalVisible] = useState(false)
  const [selectedNode, setSelectedNode] = useState<Entity | null>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    fetchGraphData()
  }, [])

  const fetchGraphData = async () => {
    setLoading(true)
    try {
      const statsData = await graphAPI.getStats()
      setStats(statsData)
      
      const graphData = await graphAPI.queryGraph('MATCH (n) RETURN n LIMIT 100')
      if (graphData.results) {
        const entityList: Entity[] = []
        const relationList: Relation[] = []
        
        graphData.results.forEach((item: any) => {
          if (item.n) {
            entityList.push({
              id: item.n.id,
              name: item.n.name,
              type: item.n.type,
              description: item.n.description
            })
          }
        })
        
        setEntities(entityList)
        setRelations(relationList)
      }
    } catch (error: any) {
      console.error('Failed to fetch graph data:', error)
      message.error('获取图谱数据失败')
    } finally {
      setLoading(false)
    }
  }

  const handleBuildGraph = async (values: any) => {
    try {
      await graphAPI.buildGraph({ text: values.text })
      message.success('图谱构建成功')
      setBuildModalVisible(false)
      fetchGraphData()
    } catch (error: any) {
      message.error('图谱构建失败: ' + error.message)
    }
  }

  const handleCreateEntity = async (values: any) => {
    try {
      await graphAPI.createEntity(values)
      message.success('实体创建成功')
      setEntityModalVisible(false)
      fetchGraphData()
    } catch (error: any) {
      message.error('实体创建失败: ' + error.message)
    }
  }

  const handleCreateRelation = async (values: any) => {
    try {
      await graphAPI.createRelation(values)
      message.success('关系创建成功')
      setRelationModalVisible(false)
      fetchGraphData()
    } catch (error: any) {
      message.error('关系创建失败: ' + error.message)
    }
  }

  const handleSearch = async (query: string) => {
    if (!query.trim()) {
      fetchGraphData()
      return
    }
    
    setLoading(true)
    try {
      const results = await graphAPI.queryGraph(query)
      message.success(`找到 ${results.results?.length || 0} 条结果`)
    } catch (error: any) {
      message.error('搜索失败: ' + error.message)
    } finally {
      setLoading(false)
    }
  }

  const drawGraph = () => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const width = canvas.width = canvas.offsetWidth
    const height = canvas.height = canvas.offsetHeight

    ctx.clearRect(0, 0, width, height)

    const nodePositions = new Map<string, { x: number, y: number }>()
    
    const centerX = width / 2
    const centerY = height / 2
    const radius = Math.min(width, height) / 3

    entities.forEach((entity, index) => {
      const angle = (index / entities.length) * 2 * Math.PI
      const x = centerX + Math.cos(angle) * radius
      const y = centerY + Math.sin(angle) * radius
      nodePositions.set(entity.id, { x, y })

      ctx.beginPath()
      ctx.arc(x, y, 20, 0, 2 * Math.PI)
      
      const colors: Record<string, string> = {
        person: '#1890ff',
        organization: '#52c41a',
        product: '#faad14',
        location: '#f5222d',
        concept: '#722ed1',
        default: '#13c2c2'
      }
      
      ctx.fillStyle = colors[entity.type] || colors.default
      ctx.fill()
      ctx.strokeStyle = '#fff'
      ctx.lineWidth = 2
      ctx.stroke()

      ctx.fillStyle = '#000'
      ctx.font = '12px Arial'
      ctx.textAlign = 'center'
      ctx.fillText(entity.name, x, y + 35)
    })

    relations.forEach((relation) => {
      const sourcePos = nodePositions.get(relation.source)
      const targetPos = nodePositions.get(relation.target)
      
      if (sourcePos && targetPos) {
        ctx.beginPath()
        ctx.moveTo(sourcePos.x, sourcePos.y)
        ctx.lineTo(targetPos.x, targetPos.y)
        ctx.strokeStyle = 'rgba(24, 144, 255, 0.5)'
        ctx.lineWidth = 2
        ctx.stroke()
        
        const midX = (sourcePos.x + targetPos.x) / 2
        const midY = (sourcePos.y + targetPos.y) / 2
        ctx.fillStyle = '#666'
        ctx.font = '10px Arial'
        ctx.fillText(relation.relation, midX, midY)
      }
    })
  }

  useEffect(() => {
    if (!loading) {
      drawGraph()
    }
  }, [entities, relations, loading])

  const entityColors: Record<string, string> = {
    person: 'blue',
    organization: 'green',
    product: 'orange',
    location: 'red',
    concept: 'purple',
    default: 'cyan'
  }

  return (
    <div className="p-6 space-y-6">
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-white mb-2">知识图谱管理</h1>
        <p className="text-white/70">构建和查询实体关系网络</p>
      </div>

      {/* 统计卡片 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={8}>
          <Card className="glass-card">
            <Statistic
              title={<span className="text-white/80">实体总数</span>}
              value={stats?.entity_count || 0}
              prefix={<NodeIndexOutlined />}
              valueStyle={{ color: '#fff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="glass-card">
            <Statistic
              title={<span className="text-white/80">关系总数</span>}
              value={stats?.relation_count || 0}
              prefix={<ApertureOutlined />}
              valueStyle={{ color: '#fff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card className="glass-card">
            <Statistic
              title={<span className="text-white/80">图谱密度</span>}
              value={stats?.density || 0}
              precision={3}
              prefix={<RadarChartOutlined />}
              valueStyle={{ color: '#fff' }}
            />
          </Card>
        </Col>
      </Row>

      {/* 操作按钮 */}
      <Card className="glass-card">
        <Space wrap>
          <Button 
            type="primary" 
            icon={<PlusOutlined />} 
            onClick={() => setBuildModalVisible(false)}
            className="btn-primary"
          >
            构建图谱
          </Button>
          <Button 
            icon={<NodeIndexOutlined />} 
            onClick={() => setEntityModalVisible(true)}
          >
            添加实体
          </Button>
          <Button 
            icon={<ApertureOutlined />} 
            onClick={() => setRelationModalVisible(true)}
          >
            添加关系
          </Button>
          <Button 
            icon={<SearchOutlined />} 
            onClick={fetchGraphData}
          >
            刷新图谱
          </Button>
        </Space>
      </Card>

      {/* 图谱可视化 */}
      <Card className="glass-card" title={<span className="text-white">图谱可视化</span>}>
        {loading ? (
          <div className="flex items-center justify-center h-96">
            <Spin size="large" />
          </div>
        ) : (
          <div className="relative bg-white/5 rounded-lg overflow-hidden" style={{ height: '500px' }}>
            <canvas 
              ref={canvasRef} 
              className="w-full h-full"
              style={{ cursor: 'pointer' }}
            />
            {entities.length === 0 && (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="text-center text-white/50">
                  <NodeIndexOutlined className="text-6xl mb-4" />
                  <p>暂无图谱数据</p>
                  <p className="text-sm">请先构建图谱或添加实体</p>
                </div>
              </div>
            )}
          </div>
        )}
      </Card>

      {/* 实体列表 */}
      <Card className="glass-card" title={<span className="text-white">实体列表</span>}>
        <div className="space-y-2 max-h-96 overflow-y-auto">
          {entities.map((entity) => (
            <div 
              key={entity.id} 
              className="bg-white/10 p-3 rounded-lg flex items-center justify-between hover:bg-white/20 transition-colors cursor-pointer"
              onClick={() => setSelectedNode(entity)}
            >
              <div className="flex items-center space-x-3">
                <div 
                  className="w-4 h-4 rounded-full"
                  style={{ backgroundColor: entityColors[entity.type] || entityColors.default }}
                />
                <div>
                  <div className="text-white font-medium">{entity.name}</div>
                  <div className="text-white/60 text-sm">{entity.type}</div>
                </div>
              </div>
              <Tag color={entityColors[entity.type]}>{entity.type}</Tag>
            </div>
          ))}
        </div>
      </Card>

      {/* 构建图谱模态框 */}
      <Modal
        title="构建知识图谱"
        open={buildModalVisible}
        onCancel={() => setBuildModalVisible(false)}
        footer={null}
      >
        <Form onFinish={handleBuildGraph} layout="vertical">
          <Form.Item
            name="text"
            label="文本内容"
            rules={[{ required: true, message: '请输入文本内容' }]}
          >
            <TextArea rows={8} placeholder="输入要构建图谱的文本内容..." />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              构建图谱
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* 添加实体模态框 */}
      <Modal
        title="添加实体"
        open={entityModalVisible}
        onCancel={() => setEntityModalVisible(false)}
        footer={null}
      >
        <Form onFinish={handleCreateEntity} layout="vertical">
          <Form.Item
            name="name"
            label="实体名称"
            rules={[{ required: true, message: '请输入实体名称' }]}
          >
            <Input placeholder="例如：张三、Apple公司" />
          </Form.Item>
          <Form.Item
            name="type"
            label="实体类型"
            rules={[{ required: true, message: '请选择实体类型' }]}
          >
            <Select placeholder="选择类型">
              <Select.Option value="person">人物</Select.Option>
              <Select.Option value="organization">组织</Select.Option>
              <Select.Option value="product">产品</Select.Option>
              <Select.Option value="location">地点</Select.Option>
              <Select.Option value="concept">概念</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item name="description" label="描述">
            <TextArea rows={3} placeholder="实体描述（可选）" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              添加实体
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* 添加关系模态框 */}
      <Modal
        title="添加关系"
        open={relationModalVisible}
        onCancel={() => setRelationModalVisible(false)}
        footer={null}
      >
        <Form onFinish={handleCreateRelation} layout="vertical">
          <Form.Item
            name="source"
            label="源实体"
            rules={[{ required: true, message: '请输入源实体名称' }]}
          >
            <Select
              showSearch
              placeholder="选择源实体"
              filterOption={(input, option) =>
                (option?.label ?? '').toLowerCase().includes(input.toLowerCase())
              }
              options={entities.map(e => ({ label: e.name, value: e.name }))}
            />
          </Form.Item>
          <Form.Item
            name="target"
            label="目标实体"
            rules={[{ required: true, message: '请输入目标实体名称' }]}
          >
            <Select
              showSearch
              placeholder="选择目标实体"
              filterOption={(input, option) =>
                (option?.label ?? '').toLowerCase().includes(input.toLowerCase())
              }
              options={entities.map(e => ({ label: e.name, value: e.name }))}
            />
          </Form.Item>
          <Form.Item
            name="relation"
            label="关系类型"
            rules={[{ required: true, message: '请输入关系类型' }]}
          >
            <Select placeholder="选择关系类型">
              <Select.Option value="knows">认识</Select.Option>
              <Select.Option value="works_for">工作于</Select.Option>
              <Select.Option value="located_in">位于</Select.Option>
              <Select.Option value="produces">生产</Select.Option>
              <Select.Option value="related_to">相关</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item name="weight" label="权重">
            <Input type="number" placeholder="0-1之间" />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" block>
              添加关系
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      {/* 节点详情抽屉 */}
      <Drawer
        title="实体详情"
        placement="right"
        onClose={() => setSelectedNode(null)}
        open={!!selectedNode}
      >
        {selectedNode && (
          <div className="space-y-4">
            <div>
              <div className="text-white/60 text-sm mb-1">名称</div>
              <div className="text-white text-lg font-medium">{selectedNode.name}</div>
            </div>
            <div>
              <div className="text-white/60 text-sm mb-1">类型</div>
              <Tag color={entityColors[selectedNode.type]}>{selectedNode.type}</Tag>
            </div>
            {selectedNode.description && (
              <div>
                <div className="text-white/60 text-sm mb-1">描述</div>
                <div className="text-white">{selectedNode.description}</div>
              </div>
            )}
          </div>
        )}
      </Drawer>
    </div>
  )
}

export default KnowledgeGraphPage