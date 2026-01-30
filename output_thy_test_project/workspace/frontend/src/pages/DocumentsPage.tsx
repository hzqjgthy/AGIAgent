import React, { useState, useEffect } from 'react';
import { Layout, Button, Upload, Table, Tag, message, Modal, Card, Statistic, Row, Col, Progress } from 'antd';
import { UploadOutlined, FileOutlined, CheckCircleOutlined, LoadingOutlined, CloseCircleOutlined } from '@ant-design/icons';
import { documentAPI } from '../services/api';
import type { UploadProps } from 'antd';

const { Header, Content } = Layout;

interface Document {
  id: number;
  filename: string;
  original_filename: string;
  file_size: number;
  status: string;
  chunk_count: number;
  created_at: string;
}

const DocumentsPage: React.FC = () => {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [stats, setStats] = useState({ total: 0, completed: 0, processing: 0, failed: 0 });
  const [processingDocId, setProcessingDocId] = useState<number | null>(null);

  useEffect(() => {
    loadDocuments();
    loadStats();
  }, []);

  const loadDocuments = async () => {
    setLoading(true);
    try {
      const data = await documentAPI.getDocuments();
      setDocuments(data || []);
    } catch (error) {
      message.error('加载文档列表失败');
    } finally {
      setLoading(false);
    }
  };

  const loadStats = async () => {
    try {
      const data = await documentAPI.getStats();
      setStats(data);
    } catch (error) {
      console.error('加载统计信息失败', error);
    }
  };

  const handleUpload: UploadProps['customRequest'] = async (options) => {
    const { file, onSuccess, onError } = options;
    setUploading(true);

    try {
      const result = await documentAPI.uploadDocument(file as File);
      message.success('文档上传成功');
      onSuccess?.(result);
      loadDocuments();
      loadStats();
      
      // 自动处理文档
      await handleProcess(result.id);
    } catch (error) {
      message.error('文档上传失败');
      onError?.(error as Error);
    } finally {
      setUploading(false);
    }
  };

  const handleProcess = async (documentId: number) => {
    setProcessingDocId(documentId);
    try {
      await documentAPI.processDocument(documentId, true, true);
      message.success('文档处理完成');
      loadDocuments();
      loadStats();
    } catch (error) {
      message.error('文档处理失败');
    } finally {
      setProcessingDocId(null);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await documentAPI.deleteDocument(id);
      message.success('删除成功');
      loadDocuments();
      loadStats();
    } catch (error) {
      message.error('删除失败');
    }
  };

  const getStatusTag = (status: string) => {
    switch (status) {
      case 'completed':
        return <Tag icon={<CheckCircleOutlined />} color="success">已完成</Tag>;
      case 'processing':
        return <Tag icon={<LoadingOutlined />} color="processing">处理中</Tag>;
      case 'failed':
        return <Tag icon={<CloseCircleOutlined />} color="error">失败</Tag>;
      default:
        return <Tag>{status}</Tag>;
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  };

  const columns = [
    {
      title: '文件名',
      dataIndex: 'original_filename',
      key: 'original_filename',
      render: (text: string) => (
        <span className="flex items-center">
          <FileOutlined className="mr-2" />
          {text}
        </span>
      ),
    },
    {
      title: '大小',
      dataIndex: 'file_size',
      key: 'file_size',
      render: (size: number) => formatFileSize(size),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => getStatusTag(status),
    },
    {
      title: '文本块',
      dataIndex: 'chunk_count',
      key: 'chunk_count',
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => new Date(date).toLocaleString(),
    },
    {
      title: '操作',
      key: 'actions',
      render: (_: any, record: Document) => (
        <Button
          danger
          size="small"
          onClick={() => handleDelete(record.id)}
        >
          删除
        </Button>
      ),
    },
  ];

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header className="bg-white shadow-sm px-6">
        <h1 className="text-2xl font-bold">文档管理</h1>
      </Header>
      
      <Content style={{ padding: '24px', backgroundColor: '#f0f2f5' }}>
        <Card className="mb-6">
          <Row gutter={16}>
            <Col span={6}>
              <Statistic title="总文档" value={stats.total} />
            </Col>
            <Col span={6}>
              <Statistic title="已完成" value={stats.completed} valueStyle={{ color: '#3f8600' }} />
            </Col>
            <Col span={6}>
              <Statistic title="处理中" value={stats.processing} valueStyle={{ color: '#1890ff' }} />
            </Col>
            <Col span={6}>
              <Statistic title="失败" value={stats.failed} valueStyle={{ color: '#cf1322' }} />
            </Col>
          </Row>
        </Card>

        <Card title="上传文档" className="mb-6">
          <Upload
            customRequest={handleUpload}
            showUploadList={false}
            accept=".pdf,.txt,.md,.docx"
          >
            <Button 
              icon={<UploadOutlined />} 
              loading={uploading}
              size="large"
            >
              上传文档
            </Button>
          </Upload>
          <p className="text-gray-500 mt-2">
            支持格式: PDF, TXT, MD, DOCX (最大10MB)
          </p>
          {processingDocId && (
            <div className="mt-4">
              <Progress percent={50} status="active" />
              <p className="text-center">正在处理文档...</p>
            </div>
          )}
        </Card>

        <Card title="文档列表">
          <Table
            dataSource={documents}
            columns={columns}
            rowKey="id"
            loading={loading}
            pagination={{ pageSize: 10 }}
          />
        </Card>
      </Content>
    </Layout>
  );
};

export default DocumentsPage;