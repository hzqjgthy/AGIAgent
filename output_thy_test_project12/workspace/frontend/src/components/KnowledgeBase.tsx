import React, { useState, useEffect } from 'react';
import {
  Card,
  Button,
  List,
  Modal,
  Form,
  Input,
  Upload,
  message,
  Tag,
  Space,
  Progress,
  Popconfirm,
  Descriptions,
  Tabs,
  Table,
  Statistic,
  Row,
  Col,
} from 'antd';
import {
  PlusOutlined,
  UploadOutlined,
  DeleteOutlined,
  FileTextOutlined,
  DatabaseOutlined,
  SearchOutlined,
} from '@ant-design/icons';
import { knowledgeAPI } from '../utils/api';
import type { UploadProps } from 'antd';

interface KnowledgeBase {
  id: number;
  name: string;
  description: string;
  document_count: number;
  total_chunks: number;
  is_active: boolean;
  enable_graph: boolean;
  created_at: string;
}

interface Document {
  id: number;
  title: string;
  filename: string;
  file_type: string;
  file_size: number;
  status: string;
  chunk_count: number;
  word_count: number;
  vectorized: boolean;
  entities_extracted: number;
  relationships_extracted: number;
  created_at: string;
}

const KnowledgeBase: React.FC = () => {
  const [knowledgeBases, setKnowledgeBases] = useState<KnowledgeBase[]>([]);
  const [selectedKB, setSelectedKB] = useState<KnowledgeBase | null>(null);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [searchResults, setSearchResults] = useState<any>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [form] = Form.useForm();
  const [searchForm] = Form.useForm();

  useEffect(() => {
    loadKnowledgeBases();
  }, []);

  const loadKnowledgeBases = async () => {
    setLoading(true);
    try {
      const response = await knowledgeAPI.getKnowledgeBases();
      setKnowledgeBases(response.data.knowledge_bases);
    } catch (error: any) {
      message.error('加载知识库失败');
    } finally {
      setLoading(false);
    }
  };

  const loadDocuments = async (kbId: number) => {
    setLoading(true);
    try {
      const response = await knowledgeAPI.getDocuments(kbId);
      setDocuments(response.data.documents);
    } catch (error: any) {
      message.error('加载文档列表失败');
    } finally {
      setLoading(false);
    }
  };

  const createKnowledgeBase = async (values: any) => {
    try {
      await knowledgeAPI.createKnowledgeBase(
        values.name,
        values.description,
        values.chunk_size,
        values.chunk_overlap,
        values.enable_graph
      );
      message.success('知识库创建成功');
      setCreateModalVisible(false);
      form.resetFields();
      loadKnowledgeBases();
    } catch (error: any) {
      message.error(error.response?.data?.detail || '创建失败');
    }
  };

  const deleteKnowledgeBase = async (kbId: number) => {
    try {
      await knowledgeAPI.deleteKnowledgeBase(kbId);
      message.success('知识库已删除');
      if (selectedKB?.id === kbId) {
        setSelectedKB(null);
        setDocuments([]);
      }
      loadKnowledgeBases();
    } catch (error: any) {
      message.error('删除失败');
    }
  };

  const uploadDocument = async (options: any) => {
    const { file } = options;
    if (!selectedKB) {
      message.error('请先选择知识库');
      return;
    }

    setUploading(true);
    setUploadProgress(0);

    const interval = setInterval(() => {
      setUploadProgress((prev) => {
        if (prev >= 90) {
          clearInterval(interval);
          return 90;
        }
        return prev + 10;
      });
    }, 500);

    try {
      await knowledgeAPI.uploadDocument(selectedKB.id, file);
      clearInterval(interval);
      setUploadProgress(100);
      message.success('文档上传成功，正在处理中...');
      setUploadModalVisible(false);
      loadDocuments(selectedKB.id);
      loadKnowledgeBases();
    } catch (error: any) {
      clearInterval(interval);
      message.error(error.response?.data?.detail || '上传失败');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const deleteDocument = async (docId: number) => {
    try {
      await knowledgeAPI.deleteDocument(docId);
      message.success('文档已删除');
      if (selectedKB) {
        loadDocuments(selectedKB.id);
        loadKnowledgeBases();
      }
    } catch (error: any) {
      message.error('删除失败');
    }
  };

  const searchKnowledge = async (values: any) => {
    if (!selectedKB) {
      message.error('请先选择知识库');
      return;
    }

    setLoading(true);
    try {
      const response = await knowledgeAPI.search(selectedKB.id, values.query, values.k || 5);
      setSearchResults(response.data);
    } catch (error: any) {
      message.error('搜索失败');
    } finally {
      setLoading(false);
    }
  };

  const uploadProps: UploadProps = {
    name: 'file',
    multiple: false,
    showUploadList: false,
    customRequest: uploadDocument,
    accept: '.txt,.md,.pdf,.docx',
  };

  const documentColumns = [
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename',
      render: (text: string, record: Document) => (
        <Space>
          <FileTextOutlined />
          {text}
        </Space>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const colorMap: Record<string, string> = {
          processing: 'processing',
          completed: 'success',
          failed: 'error',
        };
        const textMap: Record<string, string> = {
          processing: '处理中',
          completed: '已完成',
          failed: '失败',
        };
        return <Tag color={colorMap[status]}>{textMap[status] || status}</Tag>;
      },
    },
    {
      title: '分块数',
      dataIndex: 'chunk_count',
      key: 'chunk_count',
    },
    {
      title: '实体数',
      dataIndex: 'entities_extracted',
      key: 'entities_extracted',
    },
    {
      title: '关系数',
      dataIndex: 'relationships_extracted',
      key: 'relationships_extracted',
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: Document) => (
        <Popconfirm
          title="确定要删除这个文档吗？"
          onConfirm={() => deleteDocument(record.id)}
          okText="确定"
          cancelText="取消"
        >
          <Button type="link" danger icon={<DeleteOutlined />}>
            删除
          </Button>
        </Popconfirm>
      ),
    },
  ];

  return (
    <div style={{ padding: '24px', background: '#f0f2f5', minHeight: '100vh' }}>
      <Row gutter={16} style={{ marginBottom: '24px' }}>
        <Col span={24}>
          <Card
            title="知识库管理"
            extra={
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => setCreateModalVisible(true)}
              >
                创建知识库
              </Button>
            }
          >
            <List
              grid={{ gutter: 16, xs: 1, sm: 2, md: 3, lg: 4, xl: 4, xxl: 6 }}
              dataSource={knowledgeBases}
              renderItem={(kb) => (
                <List.Item>
                  <Card
                    hoverable
                    style={{
                      border: selectedKB?.id === kb.id ? '2px solid #1890ff' : '1px solid #e8e8e8',
                    }}
                    onClick={() => {
                      setSelectedKB(kb);
                      loadDocuments(kb.id);
                      setSearchResults(null);
                    }}
                    actions={[
                      <Popconfirm
                        title="确定要删除这个知识库吗？"
                        onConfirm={(e) => {
                          e?.stopPropagation();
                          deleteKnowledgeBase(kb.id);
                        }}
                        onCancel={(e) => e?.stopPropagation()}
                        okText="确定"
                        cancelText="取消"
                      >
                        <DeleteOutlined key="delete" style={{ color: '#ff4d4f' }} />
                      </Popconfirm>,
                    ]}
                  >
                    <Card.Meta
                      avatar={<DatabaseOutlined style={{ fontSize: '32px', color: '#1890ff' }} />}
                      title={kb.name}
                      description={
                        <div>
                          <div style={{ fontSize: '12px', marginBottom: '8px' }}>
                            {kb.description || '暂无描述'}
                          </div>
                          <Space size="small">
                            <Tag color="blue">{kb.document_count} 文档</Tag>
                            <Tag color="green">{kb.total_chunks} 分块</Tag>
                          </Space>
                          {kb.enable_graph && <Tag color="purple">GraphRAG</Tag>}
                        </div>
                      }
                    />
                  </Card>
                </List.Item>
              )}
            />
          </Card>
        </Col>
      </Row>

      {selectedKB && (
        <Card
          title={`${selectedKB.name} - 详情`}
          style={{ marginBottom: '24px' }}
        >
          <Row gutter={16} style={{ marginBottom: '16px' }}>
            <Col span={6}>
              <Statistic title="文档总数" value={selectedKB.document_count} prefix={<FileTextOutlined />} />
            </Col>
            <Col span={6}>
              <Statistic title="分块总数" value={selectedKB.total_chunks} />
            </Col>
            <Col span={6}>
              <Statistic title="启用图谱" value={selectedKB.enable_graph ? '是' : '否'} />
            </Col>
            <Col span={6}>
              <Button
                type="primary"
                icon={<UploadOutlined />}
                onClick={() => setUploadModalVisible(true)}
              >
                上传文档
              </Button>
            </Col>
          </Row>

          <Tabs
            defaultActiveKey="documents"
            items={[
              {
                key: 'documents',
                label: '文档列表',
                children: (
                  <Table
                    dataSource={documents}
                    columns={documentColumns}
                    rowKey="id"
                    loading={loading}
                    pagination={{ pageSize: 10 }}
                  />
                ),
              },
              {
                key: 'search',
                label: '知识搜索',
                children: (
                  <div>
                    <Form form={searchForm} layout="inline" onFinish={searchKnowledge}>
                      <Form.Item name="query" rules={[{ required: true, message: '请输入搜索内容' }]}>
                        <Input.Search
                          placeholder="输入搜索内容..."
                          enterButton={<SearchOutlined />}
                          onSearch={(value) => searchForm.submit()}
                          style={{ width: 400 }}
                        />
                      </Form.Item>
                      <Form.Item name="k" label="返回数量">
                        <Input type="number" defaultValue={5} min={1} max={20} />
                      </Form.Item>
                    </Form>

                    {searchResults && (
                      <Card style={{ marginTop: '16px' }} title={`搜索结果: ${searchResults.total_results} 条`}>
                        <Tabs
                          defaultActiveKey="vector"
                          items={[
                            {
                              key: 'vector',
                              label: '向量检索结果',
                              children: (
                                <List
                                  dataSource={searchResults.vector_results || []}
                                  renderItem={(item: any, index: number) => (
                                    <List.Item>
                                      <Card size="small" style={{ width: '100%' }}>
                                        <div style={{ marginBottom: '8px' }}>
                                          <Tag color="blue">#{index + 1}</Tag>
                                          <Tag color="green">相似度</Tag>
                                        </div>
                                        <div>{item.content}</div>
                                      </Card>
                                    </List.Item>
                                  )}
                                />
                              ),
                            },
                            {
                              key: 'graph',
                              label: '图谱检索结果',
                              children: (
                                <List
                                  dataSource={searchResults.graph_results || []}
                                  renderItem={(item: any) => (
                                    <List.Item>
                                      <Card size="small" style={{ width: '100%' }}>
                                        <Descriptions size="small" column={1}>
                                          <Descriptions.Item label="类型">{item.type}</Descriptions.Item>
                                          <Descriptions.Item label="名称">{item.name}</Descriptions.Item>
                                          {item.description && (
                                            <Descriptions.Item label="描述">{item.description}</Descriptions.Item>
                                          )}
                                        </Descriptions>
                                      </Card>
                                    </List.Item>
                                  )}
                                />
                              ),
                            },
                          ]}
                        />
                      </Card>
                    )}
                  </div>
                ),
              },
            ]}
          />
        </Card>
      )}

      {/* 创建知识库模态框 */}
      <Modal
        title="创建知识库"
        open={createModalVisible}
        onCancel={() => setCreateModalVisible(false)}
        onOk={() => form.submit()}
        width={600}
      >
        <Form form={form} layout="vertical" onFinish={createKnowledgeBase}>
          <Form.Item
            name="name"
            label="知识库名称"
            rules={[{ required: true, message: '请输入知识库名称' }]}
          >
            <Input placeholder="例如: 产品文档库" />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input.TextArea rows={3} placeholder="知识库的简要描述..." />
          </Form.Item>
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item
                name="chunk_size"
                label="分块大小"
                initialValue={1000}
                rules={[{ required: true }]}
              >
                <Input type="number" min={100} max={5000} />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item
                name="chunk_overlap"
                label="分块重叠"
                initialValue={200}
                rules={[{ required: true }]}
              >
                <Input type="number" min={0} max={1000} />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item
            name="enable_graph"
            label="启用 GraphRAG"
            valuePropName="checked"
            initialValue={true}
          >
            <input type="checkbox" />
          </Form.Item>
        </Form>
      </Modal>

      {/* 上传文档模态框 */}
      <Modal
        title="上传文档"
        open={uploadModalVisible}
        onCancel={() => setUploadModalVisible(false)}
        footer={null}
        width={600}
      >
        <div style={{ textAlign: 'center', padding: '40px 0' }}>
          <Upload.Dragger {...uploadProps} showUploadList={false}>
            <p className="ant-upload-drag-icon">
              <UploadOutlined style={{ fontSize: '48px', color: '#1890ff' }} />
            </p>
            <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
            <p className="ant-upload-hint">支持 PDF、TXT、MD、DOCX 格式</p>
          </Upload.Dragger>
          {uploading && (
            <Progress
              percent={uploadProgress}
              status="active"
              style={{ marginTop: '24px' }}
            />
          )}
        </div>
      </Modal>
    </div>
  );
};

export default KnowledgeBase;