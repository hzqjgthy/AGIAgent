import React, { useState, useEffect } from 'react';
import {
  Layout, Button, Card, Table, Modal, Form, Input, Upload, Tag,
  Space, message, Popconfirm, Progress, Typography, List, Statistic,
  Row, Col, Drawer, Descriptions, Tooltip
} from 'antd';
import {
  PlusOutlined, UploadOutlined, DeleteOutlined, FileTextOutlined,
  DatabaseOutlined, CloudUploadOutlined, BookOutlined, InfoCircleOutlined
} from '@ant-design/icons';
import { knowledgeAPI } from '../services/api';
import './KnowledgeBase.css';

const { Title, Text, Paragraph } = Typography;
const { Dragger } = Upload;

const KnowledgeBase = () => {
  const [form] = Form.useForm();
  
  // 状态管理
  const [knowledgeBases, setKnowledgeBases] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [createModalVisible, setCreateModalVisible] = useState(false);
  const [selectedKB, setSelectedKB] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [detailDrawerVisible, setDetailDrawerVisible] = useState(false);
  const [currentDocument, setCurrentDocument] = useState(null);
  const [statistics, setStatistics] = useState({
    totalKBs: 0,
    totalDocs: 0,
    activeKBs: 0,
  });
  
  // 初始化
  useEffect(() => {
    loadKnowledgeBases();
  }, []);
  
  // 加载知识库列表
  const loadKnowledgeBases = async () => {
    setLoading(true);
    try {
      const response = await knowledgeAPI.getKnowledgeBases({ page: 1, page_size: 100 });
      setKnowledgeBases(response.items || []);
      
      // 计算统计数据
      const items = response.items || [];
      setStatistics({
        totalKBs: items.length,
        totalDocs: items.reduce((sum, kb) => sum + (kb.document_count || 0), 0),
        activeKBs: items.filter(kb => kb.is_active).length,
      });
    } catch (error) {
      console.error('加载知识库失败:', error);
    } finally {
      setLoading(false);
    }
  };
  
  // 加载文档列表
  const loadDocuments = async (kbId) => {
    try {
      const response = await knowledgeAPI.getDocuments(kbId, { page: 1, page_size: 100 });
      setDocuments(response.items || []);
    } catch (error) {
      console.error('加载文档失败:', error);
    }
  };
  
  // 创建知识库
  const handleCreateKB = async (values) => {
    try {
      await knowledgeAPI.createKnowledgeBase(values);
      message.success('知识库创建成功');
      setCreateModalVisible(false);
      form.resetFields();
      loadKnowledgeBases();
    } catch (error) {
      console.error('创建知识库失败:', error);
    }
  };
  
  // 删除知识库
  const handleDeleteKB = async (id) => {
    try {
      await knowledgeAPI.deleteKnowledgeBase(id);
      message.success('知识库已删除');
      if (selectedKB?.id === id) {
        setSelectedKB(null);
        setDocuments([]);
      }
      loadKnowledgeBases();
    } catch (error) {
      console.error('删除知识库失败:', error);
    }
  };
  
  // 上传文档
  const handleUpload = async (file) => {
    if (!selectedKB) {
      message.error('请先选择知识库');
      return false;
    }
    
    setUploading(true);
    setUploadProgress(0);
    
    try {
      await knowledgeAPI.uploadDocument(
        selectedKB.id,
        file,
        (progress) => setUploadProgress(progress)
      );
      
      message.success('文档上传成功');
      setUploadModalVisible(false);
      loadDocuments(selectedKB.id);
      loadKnowledgeBases(); // 更新文档计数
    } catch (error) {
      console.error('上传文档失败:', error);
      message.error('上传失败');
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
    
    return false; // 阻止默认上传行为
  };
  
  // 删除文档
  const handleDeleteDocument = async (docId) => {
    if (!selectedKB) return;
    
    try {
      await knowledgeAPI.deleteDocument(selectedKB.id, docId);
      message.success('文档已删除');
      loadDocuments(selectedKB.id);
      loadKnowledgeBases();
    } catch (error) {
      console.error('删除文档失败:', error);
    }
  };
  
  // 查看文档详情
  const showDocumentDetail = (doc) => {
    setCurrentDocument(doc);
    setDetailDrawerVisible(true);
  };
  
  // 知识库表格列
  const kbColumns = [
    {
      title: '名称',
      dataIndex: 'name',
      key: 'name',
      render: (text, record) => (
        <Space>
          <DatabaseOutlined style={{ color: '#667eea' }} />
          <span style={{ fontWeight: 500 }}>{text}</span>
        </Space>
      ),
    },
    {
      title: '分类',
      dataIndex: 'category',
      key: 'category',
      render: (text) => text ? <Tag color="blue">{text}</Tag> : '-',
    },
    {
      title: '文档数',
      dataIndex: 'document_count',
      key: 'document_count',
      render: (count) => (
        <Tag color="green" icon={<FileTextOutlined />}>{count || 0}</Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      render: (active) => (
        <Tag color={active ? 'success' : 'default'}>
          {active ? '启用' : '禁用'}
        </Tag>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date) => new Date(date).toLocaleDateString(),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            size="small"
            onClick={() => {
              setSelectedKB(record);
              loadDocuments(record.id);
            }}
          >
            查看文档
          </Button>
          <Popconfirm
            title="确认删除"
            description="确定要删除这个知识库吗？"
            onConfirm={() => handleDeleteKB(record.id)}
            okText="删除"
            cancelText="取消"
          >
            <Button type="link" size="small" danger>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];
  
  // 文档表格列
  const docColumns = [
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
      render: (text, record) => (
        <Space>
          <FileTextOutlined style={{ color: '#52c41a' }} />
          <span
            style={{ cursor: 'pointer', color: '#1890ff' }}
            onClick={() => showDocumentDetail(record)}
          >
            {text}
          </span>
        </Space>
      ),
    },
    {
      title: '类型',
      dataIndex: 'file_type',
      key: 'file_type',
      render: (type) => {
        const colors = {
          'pdf': 'red',
          'docx': 'blue',
          'txt': 'default',
          'md': 'purple',
        };
        return <Tag color={colors[type] || 'default'}>{type?.toUpperCase() || '-'}</Tag>;
      },
    },
    {
      title: '分块数',
      dataIndex: 'chunk_count',
      key: 'chunk_count',
      render: (count) => <Tag color="cyan">{count || 0}</Tag>,
    },
    {
      title: '上传时间',
      dataIndex: 'uploaded_at',
      key: 'uploaded_at',
      render: (date) => new Date(date).toLocaleString(),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            size="small"
            onClick={() => showDocumentDetail(record)}
          >
            详情
          </Button>
          <Popconfirm
            title="确认删除"
            description="确定要删除这个文档吗？"
            onConfirm={() => handleDeleteDocument(record.id)}
            okText="删除"
            cancelText="取消"
          >
            <Button type="link" size="small" danger>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];
  
  return (
    <Layout className="kb-layout">
      <div className="kb-content">
        {/* 统计卡片 */}
        <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
          <Col span={8}>
            <Card>
              <Statistic
                title="知识库总数"
                value={statistics.totalKBs}
                prefix={<DatabaseOutlined />}
                valueStyle={{ color: '#667eea' }}
              />
            </Card>
          </Col>
          <Col span={8}>
            <Card>
              <Statistic
                title="文档总数"
                value={statistics.totalDocs}
                prefix={<FileTextOutlined />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col span={8}>
            <Card>
              <Statistic
                title="活跃知识库"
                value={statistics.activeKBs}
                prefix={<BookOutlined />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
        </Row>
        
        {/* 知识库列表 */}
        <Card
          title={
            <Space>
              <DatabaseOutlined />
              <span>知识库管理</span>
            </Space>
          }
          extra={
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => setCreateModalVisible(true)}
            >
              创建知识库
            </Button>
          }
          className="kb-table-card"
        >
          <Table
            columns={kbColumns}
            dataSource={knowledgeBases}
            rowKey="id"
            loading={loading}
            pagination={{ pageSize: 10 }}
          />
        </Card>
        
        {/* 文档列表 */}
        {selectedKB && (
          <Card
            title={
              <Space>
                <FileTextOutlined />
                <span>{selectedKB.name} - 文档列表</span>
              </Space>
            }
            extra={
              <Space>
                <Button
                  type="primary"
                  icon={<UploadOutlined />}
                  onClick={() => setUploadModalVisible(true)}
                >
                  上传文档
                </Button>
                <Button onClick={() => setSelectedKB(null)}>
                  返回
                </Button>
              </Space>
            }
            className="kb-table-card"
            style={{ marginTop: 24 }}
          >
            <Table
              columns={docColumns}
              dataSource={documents}
              rowKey="id"
              pagination={{ pageSize: 10 }}
            />
          </Card>
        )}
      </div>
      
      {/* 创建知识库模态框 */}
      <Modal
        title="创建知识库"
        open={createModalVisible}
        onCancel={() => {
          setCreateModalVisible(false);
          form.resetFields();
        }}
        onOk={() => form.submit()}
        okText="创建"
        cancelText="取消"
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleCreateKB}
        >
          <Form.Item
            name="name"
            label="知识库名称"
            rules={[{ required: true, message: '请输入知识库名称' }]}
          >
            <Input placeholder="例如：产品手册、技术文档等" />
          </Form.Item>
          
          <Form.Item
            name="category"
            label="分类"
          >
            <Input placeholder="例如：技术、产品、售后等" />
          </Form.Item>
          
          <Form.Item
            name="description"
            label="描述"
          >
            <Input.TextArea
              rows={4}
              placeholder="描述这个知识库的用途和内容..."
            />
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
        <div style={{ marginBottom: 16 }}>
          <Text type="secondary">
            目标知识库： <Tag color="blue">{selectedKB?.name}</Tag>
          </Text>
        </div>
        
        {uploading ? (
          <div style={{ padding: '40px 0', textAlign: 'center' }}>
            <Progress
              type="circle"
              percent={uploadProgress}
              status={uploadProgress === 100 ? 'success' : 'active'}
            />
            <div style={{ marginTop: 16 }}>
              <Text>正在处理文档...</Text>
            </div>
          </div>
        ) : (
          <Dragger
            accept=".pdf,.docx,.txt,.md"
            multiple={false}
            beforeUpload={handleUpload}
            showUploadList={false}
          >
            <p className="ant-upload-drag-icon">
              <CloudUploadOutlined style={{ fontSize: 48, color: '#667eea' }} />
            </p>
            <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
            <p className="ant-upload-hint">
              支持 PDF、DOCX、TXT、MD 格式的文档
            </p>
          </Dragger>
        )}
        
        <div style={{ marginTop: 16 }}>
          <Title level={5}>支持的文件格式：</Title>
          <List
            size="small"
            dataSource={[
              { type: 'PDF', desc: '便携式文档格式' },
              { type: 'DOCX', desc: 'Word文档' },
              { type: 'TXT', desc: '纯文本文件' },
              { type: 'MD', desc: 'Markdown文档' },
            ]}
            renderItem={(item) => (
              <List.Item>
                <Tag color="blue">{item.type}</Tag>
                <Text type="secondary">{item.desc}</Text>
              </List.Item>
            )}
          />
        </div>
      </Modal>
      
      {/* 文档详情抽屉 */}
      <Drawer
        title={
          <Space>
            <FileTextOutlined />
            <span>文档详情</span>
          </Space>
        }
        placement="right"
        width={500}
        onClose={() => setDetailDrawerVisible(false)}
        open={detailDrawerVisible}
      >
        {currentDocument && (
          <Descriptions column={1} bordered>
            <Descriptions.Item label="标题">
              {currentDocument.title}
            </Descriptions.Item>
            <Descriptions.Item label="文件类型">
              <Tag>{currentDocument.file_type?.toUpperCase()}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="分块数量">
              <Tag color="cyan">{currentDocument.chunk_count}</Tag>
            </Descriptions.Item>
            <Descriptions.Item label="状态">
              <Tag color={currentDocument.is_active ? 'success' : 'default'}>
                {currentDocument.is_active ? '启用' : '禁用'}
              </Tag>
            </Descriptions.Item>
            <Descriptions.Item label="上传时间">
              {new Date(currentDocument.uploaded_at).toLocaleString()}
            </Descriptions.Item>
            <Descriptions.Item label="文档内容">
              <div className="document-content">
                <Paragraph
                  ellipsis={{ rows: 10, expandable: true, symbol: '展开更多' }}
                >
                  {currentDocument.content}
                </Paragraph>
              </div>
            </Descriptions.Item>
          </Descriptions>
        )}
      </Drawer>
    </Layout>
  );
};

export default KnowledgeBase;