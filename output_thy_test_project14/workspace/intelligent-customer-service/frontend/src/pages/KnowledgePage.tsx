import { useState, useEffect } from 'react'
import {
  Card,
  Row,
  Col,
  Statistic,
  Table,
  Input,
  Button,
  Tag,
  Space,
  Typography,
  message,
  Modal,
  Form,
  Select,
  Descriptions
} from 'antd'
import { 
  SearchOutlined, 
  PlusOutlined,
  NodeIndexOutlined,
  ArrowRightOutlined,
  FileTextOutlined
} from '@ant-design/icons'
import { knowledgeService } from '@/services/knowledgeService'
import type { GraphEntity, GraphStats, GraphVisualizationData } from '@/types'

const { Title, Text, Paragraph } = Typography
const { Search } = Input
const { TextArea } = Input

const KnowledgePage = () => {
  const [stats, setStats] = useState<GraphStats | null>(null)
  const [entities, setEntities] = useState<GraphEntity[]>([])
  const [searchKeyword, setSearchKeyword] = useState('')
  const [loading, setLoading] = useState(false)
  const [extractModalVisible, setExtractModalVisible] = useState(false)
  const [extractLoading, setExtractLoading] = useState(false)
  const [extractedData, setExtractedData] = useState<any>(null)
  const [entityModalVisible, setEntityModalVisible] = useState(false)
  const [selectedEntity, setSelectedEntity] = useState<GraphEntity | null>(null)
  const [form] = Form.useForm()

  useEffect(() => {
    loadStats()
    loadEntities()
  }, [])

  const loadStats = async () => {
    try {
      const data = await knowledgeService.getStats()
      setStats(data)
    } catch (error) {
      console.error('加载统计信息失败:', error)
    }
  }

  const loadEntities = async (keyword?: string) => {
    try {
      setLoading(true)
      const data = await knowledgeService.searchEntities({ 
        keyword, 
        limit: 50 
      })
      setEntities(data.items || [])
    } catch (error) {
      message.error('加载实体失败')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  const handleSearch = (value: string) => {
    setSearchKeyword(value)
    loadEntities(value)
  }

  const handleExtractEntities = async (values: any) => {
    try {
      setExtractLoading(true)
      const data = await knowledgeService.extractEntities({ text: values.text })
      setExtractedData(data)
      message.success('提取成功')
      loadEntities()
      loadStats()
    } catch (error) {
      message.error('提取失败')
      console.error(error)
    } finally {
      setExtractLoading(false)
    }
  }

  const handleCreateEntity = async (values: any) => {
    try {
      await knowledgeService.createEntity(values)
      message.success('创建成功')
      setEntityModalVisible(false)
      form.resetFields()
      loadEntities()
      loadStats()
    } catch (error) {
      message.error('创建失败')
      console.error(error)
    }
  }

  const handleViewEntity = (entity: GraphEntity) => {
    setSelectedEntity(entity)
    setEntityModalVisible(true)
  }

  const handleDeleteEntity = async (entityId: string) => {
    try {
      await knowledgeService.deleteEntity(entityId)
      message.success('删除成功')
      loadEntities()
      loadStats()
    } catch (error) {
      message.error('删除失败')
      console.error(error)
    }
  }

  const columns = [
    {
      title: '实体名称',
      dataIndex: 'name',
      key: 'name',
      render: (text: string) => <Text strong>{text}</Text>
    },
    {
      title: '类型',
      dataIndex: 'type',
      key: 'type',
      render: (type: string) => <Tag color="blue">{type}</Tag>
    },
    {
      title: '属性',
      dataIndex: 'properties',
      key: 'properties',
      render: (properties: any) => {
        if (!properties) return '-'
        const keys = Object.keys(properties).slice(0, 3)
        return (
          <Space wrap>
            {keys.map(key => (
              <Tag key={key}>{key}: {String(properties[key]).slice(0, 20)}</Tag>
            ))}
            {Object.keys(properties).length > 3 && <Text type="secondary">...</Text>}
          </Space>
        )
      }
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => new Date(date).toLocaleString()
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: GraphEntity) => (
        <Space>
          <Button 
            type="link" 
            onClick={() => handleViewEntity(record)}
          >
            查看
          </Button>
          <Button 
            type="link" 
            danger
            onClick={() => handleDeleteEntity(record.id)}
          >
            删除
          </Button>
        </Space>
      )
    }
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        {/* 统计卡片 */}
        <Col span={6}>
          <Card>
            <Statistic
              title="总节点数"
              value={stats?.total_nodes || 0}
              prefix={<NodeIndexOutlined />}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="总关系数"
              value={stats?.total_relationships || 0}
              prefix={<ArrowRightOutlined />}
              valueStyle={{ color: '#cf1322' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="节点类型"
              value={stats ? Object.keys(stats.node_types).length : 0}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic
              title="关系类型"
              value={stats ? Object.keys(stats.relationship_types).length : 0}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
      </Row>

      {/* 节点类型分布 */}
      {stats && Object.keys(stats.node_types).length > 0 && (
        <Card style={{ marginTop: 16 }} title="节点类型分布">
          <Space wrap>
            {Object.entries(stats.node_types).map(([type, count]) => (
              <Tag key={type} color="blue" style={{ fontSize: 14, padding: '4px 12px' }}>
                {type}: {count}
              </Tag>
            ))}
          </Space>
        </Card>
      )}

      {/* 实体搜索和列表 */}
      <Card style={{ marginTop: 16 }}>
        <div style={{ 
          display: 'flex', 
          justifyContent: 'space-between', 
          alignItems: 'center',
          marginBottom: 16 
        }}>
          <Title level={3} style={{ margin: 0 }}>
            知识图谱实体
          </Title>
          <Space>
            <Button 
              icon={<PlusOutlined />}
              onClick={() => form.resetFields()}
            >
              手动添加实体
            </Button>
            <Button 
              type="primary"
              icon={<FileTextOutlined />}
              onClick={() => setExtractModalVisible(true)}
            >
              从文本提取
            </Button>
          </Space>
        </div>

        <Search
          placeholder="搜索实体名称或类型..."
          allowClear
          enterButton={<SearchOutlined />}
          size="large"
          onSearch={handleSearch}
          style={{ marginBottom: 16 }}
        />

        <Table
          columns={columns}
          dataSource={entities}
          rowKey="id"
          loading={loading}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 个实体`
          }}
        />
      </Card>

      {/* 文本提取模态框 */}
      <Modal
        title="从文本提取实体和关系"
        open={extractModalVisible}
        onCancel={() => {
          setExtractModalVisible(false)
          setExtractedData(null)
        }}
        footer={null}
        width={800}
      >
        <Form onFinish={handleExtractEntities} layout="vertical">
          <Form.Item
            name="text"
            label="输入文本"
            rules={[{ required: true, message: '请输入文本' }]}
          >
            <TextArea 
              rows={6} 
              placeholder="输入一段文本，系统将自动提取其中的实体和关系..."
            />
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit" loading={extractLoading} block>
              提取实体和关系
            </Button>
          </Form.Item>
        </Form>

        {extractedData && (
          <Card size="small" style={{ marginTop: 16, background: '#f5f5f5' }}>
            <Paragraph><Text strong>提取结果:</Text></Paragraph>
            <Paragraph><Text strong>实体:</Text> {extractedData.entities?.length || 0}</Paragraph>
            <Paragraph><Text strong>关系:</Text> {extractedData.relationships?.length || 0}</Paragraph>
            {extractedData.entities && extractedData.entities.length > 0 && (
              <>
                <Paragraph><Text strong>实体列表:</Text></Paragraph>
                <Space wrap>
                  {extractedData.entities.map((entity: any, index: number) => (
                    <Tag key={index} color="blue">
                      {entity.name} ({entity.type})
                    </Tag>
                  ))}
                </Space>
              </>
            )}
          </Card>
        )}
      </Modal>

      {/* 实体详情模态框 */}
      <Modal
        title="实体详情"
        open={entityModalVisible}
        onCancel={() => {
          setEntityModalVisible(false)
          setSelectedEntity(null)
        }}
        footer={null}
        width={600}
      >
        {selectedEntity && (
          <Descriptions bordered column={1}>
            <Descriptions.Item label="实体名称">{selectedEntity.name}</Descriptions.Item>
            <Descriptions.Item label="类型">{selectedEntity.type}</Descriptions.Item>
            <Descriptions.Item label="属性">
              {selectedEntity.properties ? (
                <pre style={{ margin: 0 }}>{JSON.stringify(selectedEntity.properties, null, 2)}</pre>
              ) : (
                '-'
              )}
            </Descriptions.Item>
            <Descriptions.Item label="创建时间">
              {new Date(selectedEntity.created_at).toLocaleString()}
            </Descriptions.Item>
          </Descriptions>
        )}
      </Modal>

      {/* 手动添加实体表单 */}
      <Card 
        title="手动添加实体" 
        style={{ marginTop: 16 }}
        size="small"
      >
        <Form 
          form={form}
          onFinish={handleCreateEntity}
          layout="inline"
        >
          <Form.Item
            name="name"
            rules={[{ required: true, message: '请输入实体名称' }]}
          >
            <Input placeholder="实体名称" />
          </Form.Item>
          <Form.Item
            name="type"
            rules={[{ required: true, message: '请选择类型' }]}
          >
            <Select 
              placeholder="选择类型" 
              style={{ width: 150 }}
            >
              <Select.Option value="PERSON">人物</Select.Option>
              <Select.Option value="ORGANIZATION">组织</Select.Option>
              <Select.Option value="PRODUCT">产品</Select.Option>
              <Select.Option value="CONCEPT">概念</Select.Option>
              <Select.Option value="EVENT">事件</Select.Option>
              <Select.Option value="LOCATION">地点</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item>
            <Button type="primary" htmlType="submit">
              添加
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  )
}

export default KnowledgePage