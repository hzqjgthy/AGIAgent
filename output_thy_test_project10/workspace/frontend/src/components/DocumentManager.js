import React, { useState, useEffect } from 'react';
import {
  Table,
  Upload,
  Button,
  Tag,
  Space,
  Tooltip,
  Modal,
  message,
  Progress,
  Card,
  Statistic,
  Row,
  Col,
  Popconfirm,
} from 'antd';
import {
  UploadOutlined,
  DeleteOutlined,
  FileTextOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
  ExclamationCircleOutlined,
  CloudUploadOutlined,
} from '@ant-design/icons';
import { useSelector } from 'react-redux';
import documentAPI from '../services/api';

const { Dragger } = Upload;

const DocumentManager = () => {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const { isAuthenticated } = useSelector((state) => state.auth);

  useEffect(() => {
    if (isAuthenticated) {
      fetchDocuments();
    }
  }, [isAuthenticated]);

  const fetchDocuments = async () => {
    setLoading(true);
    try {
      const response = await documentAPI.getDocuments();
      setDocuments(response.data);
    } catch (error) {
      message.error('获取文档列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (file) => {
    const maxSize = 10 * 1024 * 1024; // 10MB
    if (file.size > maxSize) {
      message.error('文件大小不能超过10MB');
      return false;
    }

    const allowedTypes = [
      'application/pdf',
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
      'text/plain',
      'text/markdown',
    ];
    if (!allowedTypes.includes(file.type)) {
      message.error('仅支持PDF、Word、TXT和Markdown文件');
      return false;
    }

    setUploading(true);
    setUploadProgress(0);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const progressInterval = setInterval(() => {
        setUploadProgress((prev) => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 10;
        });
      }, 200);

      await documentAPI.uploadDocument(formData);
      
      clearInterval(progressInterval);
      setUploadProgress(100);
      
      message.success('文档上传成功！');
      fetchDocuments();
      
      setTimeout(() => {
        setUploading(false);
        setUploadProgress(0);
      }, 1000);
    } catch (error) {
      message.error('文档上传失败');
      setUploading(false);
      setUploadProgress(0);
    }

    return false;
  };

  const handleDelete = async (docId) => {
    try {
      await documentAPI.deleteDocument(docId);
      message.success('文档删除成功');
      fetchDocuments();
    } catch (error) {
      message.error('文档删除失败');
    }
  };

  const getStatusTag = (status) => {
    const statusConfig = {
      processing: {
        color: 'processing',
        icon: <LoadingOutlined />,
        text: '处理中',
      },
      indexed: {
        color: 'success',
        icon: <CheckCircleOutlined />,
        text: '已索引',
      },
      error: {
        color: 'error',
        icon: <ExclamationCircleOutlined />,
        text: '错误',
      },
    };

    const config = statusConfig[status] || statusConfig.processing;
    return (
      <Tag icon={config.icon} color={config.color}>
        {config.text}
      </Tag>
    );
  };

  const formatFileSize = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const columns = [
    {
      title: '文件名',
      dataIndex: 'filename',
      key: 'filename',
      render: (text) => (
        <Space>
          <FileTextOutlined />
          <span>{text}</span>
        </Space>
      ),
    },
    {
      title: '文件类型',
      dataIndex: 'file_type',
      key: 'file_type',
      render: (type) => <Tag>{type.toUpperCase()}</Tag>,
    },
    {
      title: '文件大小',
      dataIndex: 'file_size',
      key: 'file_size',
      render: (size) => formatFileSize(size),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status) => getStatusTag(status),
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date) => new Date(date).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'action',
      render: (_, record) => (
        <Popconfirm
          title="确认删除"
          description="确定要删除这个文档吗？删除后将无法恢复。"
          onConfirm={() => handleDelete(record.id)}
          okText="确定"
          cancelText="取消"
        >
          <Button type="text" danger icon={<DeleteOutlined />} size="small">
            删除
          </Button>
        </Popconfirm>
      ),
    },
  ];

  const stats = {
    total: documents.length,
    indexed: documents.filter((d) => d.status === 'indexed').length,
    processing: documents.filter((d) => d.status === 'processing').length,
    error: documents.filter((d) => d.status === 'error').length,
  };

  return (
    <div className="document-manager">
      <Card className="upload-section" bordered={false}>
        <Row gutter={16}>
          <Col span={6}>
            <Statistic title="总文档数" value={stats.total} prefix={<FileTextOutlined />} />
          </Col>
          <Col span={6}>
            <Statistic
              title="已索引"
              value={stats.indexed}
              valueStyle={{ color: '#3f8600' }}
              prefix={<CheckCircleOutlined />}
            />
          </Col>
          <Col span={6}>
            <Statistic
              title="处理中"
              value={stats.processing}
              valueStyle={{ color: '#1890ff' }}
              prefix={<LoadingOutlined />}
            />
          </Col>
          <Col span={6}>
            <Statistic
              title="错误"
              value={stats.error}
              valueStyle={{ color: '#cf1322' }}
              prefix={<ExclamationCircleOutlined />}
            />
          </Col>
        </Row>
      </Card>

      <Card className="upload-card" bordered={false}>
        <Dragger
          accept=".pdf,.docx,.txt,.md"
          showUploadList={false}
          beforeUpload={handleUpload}
          disabled={uploading}
        >
          <p className="ant-upload-drag-icon">
            <CloudUploadOutlined style={{ fontSize: 48, color: '#667eea' }} />
          </p>
          <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
          <p className="ant-upload-hint">
            支持 PDF、Word、TXT、Markdown 格式，单个文件不超过10MB
          </p>
        </Dragger>
        {uploading && (
          <div className="upload-progress">
            <Progress percent={uploadProgress} status="active" />
          </div>
        )}
      </Card>

      <Card title="文档列表" bordered={false}>
        <Table
          columns={columns}
          dataSource={documents}
          rowKey="id"
          loading={loading}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 个文档`,
          }}
        />
      </Card>
    </div>
  );
};

export default DocumentManager;