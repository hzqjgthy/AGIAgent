import { useState, useEffect } from 'react';
import {
  Card,
  Form,
  Input,
  Button,
  Switch,
  Select,
  InputNumber,
  message,
  Tabs,
  Space,
  Divider,
  Typography,
  Row,
  Col,
  Tag,
  Alert,
} from 'antd';
import {
  SaveOutlined,
  RobotOutlined,
  DatabaseOutlined,
  SettingOutlined,
  SafetyOutlined,
  BellOutlined,
} from '@ant-design/icons';
import type { TabsProps } from 'antd';
import { useAuthStore } from '../store/authStore';

const { Option } = Select;
const { TextArea } = Input;
const { Title, Text } = Typography;

const SettingsPage = () => {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const { user } = useAuthStore();

  const handleSave = async (values: any) => {
    setLoading(true);
    try {
      // 模拟保存设置
      await new Promise(resolve => setTimeout(resolve, 1000));
      message.success('设置保存成功');
    } catch (error) {
      message.error('保存失败');
    } finally {
      setLoading(false);
    }
  };

  const items: TabsProps['items'] = [
    {
      key: 'llm',
      label: (
        <span>
          <RobotOutlined />
          LLM 配置
        </span>
      ),
      children: (
        <div className="space-y-6">
          <Alert
            message="语言模型配置"
            description="配置用于对话生成的语言模型参数"
            type="info"
            showIcon
          />
          
          <Form.Item
            label="LLM 提供商"
            name="llm_provider"
            initialValue="openai"
            rules={[{ required: true }]}
          >
            <Select>
              <Option value="openai">OpenAI</Option>
              <Option value="anthropic">Anthropic</Option>
              <Option value="local">本地模型</Option>
            </Select>
          </Form.Item>

          <Form.Item
            label="模型名称"
            name="llm_model"
            initialValue="gpt-3.5-turbo"
            rules={[{ required: true }]}
          >
            <Input placeholder="例如: gpt-3.5-turbo, gpt-4" />
          </Form.Item>

          <Form.Item
            label="API Key"
            name="llm_api_key"
            rules={[{ required: true }]}
          >
            <Input.Password placeholder="sk-..." />
          </Form.Item>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                label="Temperature"
                name="temperature"
                initialValue={0.7}
              >
                <InputNumber min={0} max={2} step={0.1} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item
                label="Max Tokens"
                name="max_tokens"
                initialValue={2000}
              >
                <InputNumber min={100} max={8000} step={100} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item
            label="System Prompt"
            name="system_prompt"
            initialValue="你是一个专业的客服助手，基于提供的知识库内容回答用户问题。"
          >
            <TextArea rows={4} />
          </Form.Item>
        </div>
      ),
    },
    {
      key: 'rag',
      label: (
        <span>
          <DatabaseOutlined />
          RAG 配置
        </span>
      ),
      children: (
        <div className="space-y-6">
          <Alert
            message="检索增强生成配置"
            description="配置向量检索和知识图谱参数"
            type="info"
            showIcon
          />

          <Divider orientation="left">向量检索</Divider>

          <Form.Item
            label="Embedding 模型"
            name="embedding_model"
            initialValue="text-embedding-ada-002"
          >
            <Select>
              <Option value="text-embedding-ada-002">OpenAI Ada-002</Option>
              <Option value="sentence-transformers">Sentence Transformers</Option>
              <Option value="custom">自定义模型</Option>
            </Select>
          </Form.Item>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                label="Chunk Size"
                name="chunk_size"
                initialValue={512}
              >
                <InputNumber min={128} max={2048} step={64} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item
                label="Chunk Overlap"
                name="chunk_overlap"
                initialValue={50}
              >
                <InputNumber min={0} max={256} step={10} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                label="Top K"
                name="top_k"
                initialValue={5}
                tooltip="返回最相关的 K 个文档块"
              >
                <InputNumber min={1} max={20} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item
                label="Score Threshold"
                name="score_threshold"
                initialValue={0.7}
              >
                <InputNumber min={0} max={1} step={0.05} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>

          <Divider orientation="left">知识图谱 (GraphRAG)</Divider>

          <Form.Item
            label="启用 GraphRAG"
            name="enable_graphrag"
            valuePropName="checked"
            initialValue={true}
          >
            <Switch />
          </Form.Item>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                label="最大跳数"
                name="max_hops"
                initialValue={3}
              >
                <InputNumber min={1} max={10} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item
                label="实体抽取阈值"
                name="entity_threshold"
                initialValue={0.8}
              >
                <InputNumber min={0} max={1} step={0.05} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>
        </div>
      ),
    },
    {
      key: 'database',
      label: (
        <span>
          <DatabaseOutlined />
          数据库配置
        </span>
      ),
      children: (
        <div className="space-y-6">
          <Alert
            message="数据库连接配置"
            description="配置各类数据库连接参数"
            type="warning"
            showIcon
          />

          <Divider orientation="left">PostgreSQL</Divider>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item label="Host" name="pg_host" initialValue="localhost">
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="Port" name="pg_port" initialValue={5432}>
                <InputNumber style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item label="Database" name="pg_database" initialValue="customer_service">
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="User" name="pg_user" initialValue="admin">
                <Input />
              </Form.Item>
            </Col>
          </Row>

          <Divider orientation="left">Neo4j</Divider>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item label="URI" name="neo4j_uri" initialValue="bolt://localhost:7687">
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="User" name="neo4j_user" initialValue="neo4j">
                <Input />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item label="Password" name="neo4j_password">
            <Input.Password />
          </Form.Item>

          <Divider orientation="left">Milvus</Divider>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item label="Host" name="milvus_host" initialValue="localhost">
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="Port" name="milvus_port" initialValue={19530}>
                <InputNumber style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>

          <Divider orientation="left">Redis</Divider>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item label="Host" name="redis_host" initialValue="localhost">
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="Port" name="redis_port" initialValue={6379}>
                <InputNumber style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>
        </div>
      ),
    },
    {
      key: 'system',
      label: (
        <span>
          <SettingOutlined />
          系统配置
        </span>
      ),
      children: (
        <div className="space-y-6">
          <Divider orientation="left">通用设置</Divider>

          <Form.Item
            label="系统名称"
            name="system_name"
            initialValue="智能客服系统"
          >
            <Input />
          </Form.Item>

          <Form.Item
            label="系统描述"
            name="system_description"
            initialValue="基于 RAG 和 GraphRAG 的智能客服系统"
          >
            <TextArea rows={3} />
          </Form.Item>

          <Form.Item
            label="会话超时时间（分钟）"
            name="session_timeout"
            initialValue={30}
          >
            <InputNumber min={5} max={120} style={{ width: '100%' }} />
          </Form.Item>

          <Form.Item
            label="最大并发用户数"
            name="max_concurrent_users"
            initialValue={100}
          >
            <InputNumber min={10} max={1000} style={{ width: '100%' }} />
          </Form.Item>

          <Divider orientation="left">文件上传</Divider>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                label="最大文件大小 (MB)"
                name="max_file_size"
                initialValue={10}
              >
                <InputNumber min={1} max={100} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item
                label="允许的文件类型"
                name="allowed_file_types"
                initialValue={['pdf', 'docx', 'txt', 'md']}
              >
                <Select mode="tags">
                  <Option value="pdf">PDF</Option>
                  <Option value="docx">DOCX</Option>
                  <Option value="txt">TXT</Option>
                  <Option value="md">Markdown</Option>
                  <Option value="html">HTML</Option>
                  <Option value="json">JSON</Option>
                </Select>
              </Form.Item>
            </Col>
          </Row>

          <Divider orientation="left">安全设置</Divider>

          <Form.Item
            label="启用速率限制"
            name="enable_rate_limit"
            valuePropName="checked"
            initialValue={true}
          >
            <Switch />
          </Form.Item>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                label="每分钟请求限制"
                name="rate_limit_per_minute"
                initialValue={60}
              >
                <InputNumber min={10} max={1000} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item
                label="Token 过期时间（小时）"
                name="token_expiry_hours"
                initialValue={24}
              >
                <InputNumber min={1} max={168} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>
        </div>
      ),
    },
    {
      key: 'notifications',
      label: (
        <span>
          <BellOutlined />
          通知配置
        </span>
      ),
      children: (
        <div className="space-y-6">
          <Form.Item
            label="启用邮件通知"
            name="enable_email_notifications"
            valuePropName="checked"
            initialValue={true}
          >
            <Switch />
          </Form.Item>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item label="SMTP 服务器" name="smtp_host">
                <Input placeholder="smtp.example.com" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="SMTP 端口" name="smtp_port" initialValue={587}>
                <InputNumber style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>

          <Row gutter={16}>
            <Col span={12}>
              <Form.Item label="发件人邮箱" name="email_from">
                <Input placeholder="noreply@example.com" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item label="邮箱用户名" name="email_username">
                <Input />
              </Form.Item>
            </Col>
          </Row>

          <Form.Item label="邮箱密码" name="email_password">
            <Input.Password />
          </Form.Item>

          <Divider />

          <Form.Item
            label="启用工单通知"
            name="enable_ticket_notifications"
            valuePropName="checked"
            initialValue={true}
          >
            <Switch />
          </Form.Item>

          <Form.Item
            label="启用系统更新通知"
            name="enable_system_notifications"
            valuePropName="checked"
            initialValue={true}
          >
            <Switch />
          </Form.Item>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <Title level={2} className="mb-0">系统设置</Title>
          <Text type="secondary">配置系统参数和功能</Text>
        </div>
        <Tag color="blue">当前用户: {user?.username}</Tag>
      </div>

      <Card>
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSave}
        >
          <Tabs items={items} />

          <Divider />

          <div className="flex justify-end space-x-4">
            <Button onClick={() => form.resetFields()}>
              重置
            </Button>
            <Button
              type="primary"
              htmlType="submit"
              icon={<SaveOutlined />}
              loading={loading}
              size="large"
            >
              保存设置
            </Button>
          </div>
        </Form>
      </Card>

      <Card title="系统信息">
        <Row gutter={16}>
          <Col span={8}>
            <Card size="small" className="text-center">
              <Text type="secondary">版本</Text>
              <Title level={4} className="mb-0">v1.0.0</Title>
            </Card>
          </Col>
          <Col span={8}>
            <Card size="small" className="text-center">
              <Text type="secondary">技术栈</Text>
              <Title level={4} className="mb-0">RAG + GraphRAG</Title>
            </Card>
          </Col>
          <Col span={8}>
            <Card size="small" className="text-center">
              <Text type="secondary">状态</Text>
              <Title level={4} className="mb-0">
                <Tag color="success">运行中</Tag>
              </Title>
            </Card>
          </Col>
        </Row>
      </Card>
    </div>
  );
};

export default SettingsPage;