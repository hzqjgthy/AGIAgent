import { useState, useEffect } from 'react';
import {
  Card,
  Table,
  Button,
  Upload,
  Modal,
  Form,
  Select,
  Tag,
  Space,
  Popconfirm,
  message,
  Progress,
  List,
  Tooltip,
  Row,
  Col,
  Statistic,
} from 'antd';
import {
  UploadOutlined,
  FileTextOutlined,
  DeleteOutlined,
  EyeOutlined,
  InboxOutlined,
  FilePdfOutlined,
  FileWordOutlined,
  FileMarkdownOutlined,
  FileOutlined,
} from '@ant-design/icons';
import type { UploadProps } from 'antd';
import { documentAPI, knowledgeAPI } from '../services/api';
import type { Document, KnowledgeBase } from '../types';

const { Dragger } = Upload;
const { Option } = Select;

const DocumentPage = () => {
  const [loading, setLoading] = useState(false);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [knowledgeBases, setKnowledgeBases] = useState<KnowledgeBase[]>([]);
  const [selectedKB, setSelectedKB] = useState<string>();
  const [uploadModalVisible, setUploadModalVisible] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [uploading, setUploading] = useState(false);
  const [previewDoc, setPreviewDoc] = useState<Document | null>(null);

  useEffect(() => {
    fetchDocuments();
    fetchKnowledgeBases();
  }, [selectedKB]);

  const fetchDocuments = async () => {
    setLoading(true);
    try {
      const response = await documentAPI.list({
        kb_id: selectedKB,
        page: 1,
        page_size: 100,
      });
      setDocuments(response.data.items || []);
    } catch (error) {
      message.error('获取文档列表失败');
    } finally {
      setLoading(false);
    }
  };

  const fetchKnowledgeBases = async () => {
    try {
      const response = await knowledgeAPI.list({ page: 1, page_size: 100 });
      setKnowledgeBases(response.data.items || []);
    } catch (error) {
      console.error('Failed to fetch knowledge bases:', error);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await documentAPI.delete(id);
      message.success('删除成功');
      fetchDocuments();
    } catch (error) {
      message.error('删除失败');
    }
  };

  const uploadProps: UploadProps = {
    name: 'file',
    multiple: true,
    accept: '.pdf,.doc,.docx,.txt,.md,.html,.json',
    beforeUpload: () => false,
    onChange: (info) => {
      const { fileList } = info;
      if (fileList.length > 0) {
        handleUpload(fileList[0].originFileObj);
      }
    },
  };

  const handleUpload = async (file: File) => {
    if (!selectedKB) {
      message.error('请先选择知识库');
      return;
    }

    setUploading(true);
    setUploadProgress(0);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('kb_id', selectedKB);

    try {
      await documentAPI.upload(formData);
      message.success('上传成功');
      setUploadProgress(100);
      setTimeout(() => {
        setUploadModalVisible(false);
        setUploadProgress(0);
        fetchDocuments();
      }, 1000);
    } catch (error: any) {
      message.error(error.response?.data?.detail || '上传失败');
      setUploadProgress(0);
    } finally {
      setUploading(false);
    }
  };

  const getFileIcon = (fileType: string) => {
    const type = fileType.toLowerCase();
    if (type === 'pdf') return <FilePdfOutlined style={{ color: '#ff4d4f', fontSize: 24 }} />;
    if (type.includes('doc')) return <FileWordOutlined style={{ color: '#1890ff', fontSize: 24 }} />;
    if (type === 'md' || type === 'markdown') return <FileMarkdownOutlined style={{ color: '#52c41a', fontSize: 24 }} />;
    return <FileOutlined style={{ color: '#8c8c8c', fontSize: 24 }} />;
  };

  const columns = [
    {
      title: '文件名',
      dataIndex: 'title',
      key: 'title',
      render: (text: string, record: Document) => (
        <Space>
          {getFileIcon(record.file_type)}
          <span className="font-medium">{text}</span>
        </Space>
      ),
    },
    {
      title: '知识库',
      dataIndex: 'kb_id',
      key: 'kb_id',
      render: (kbId: string) => {
        const kb = knowledgeBases.find((k) => k.id === kbId);
        return <Tag color="blue">{kb?.name || '未知'}</Tag>;
      },
    },
    {
      title: '文件大小',
      dataIndex: 'file_size',
      key: 'file_size',
      render: (size: number) => `${(size / 1024).toFixed(2)} KB`,
    },
    {
      title: '分块数量',
      dataIndex: 'chunk_count',
      key: 'chunk_count',
      render: (count: number) => (
        <Tag color="purple">{count || 0} 块</Tag>
      ),
    },
    {
      title: '索引状态',
      dataIndex: 'is_indexed',
      key: 'is_indexed',
      render: (indexed: boolean) => (
        <Tag color={indexed ? 'green' : 'orange'}>
          {indexed ? '已索引' : '待索引'}
        </Tag>
      ),
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (date: string) => new Date(date).toLocaleString(),
    },
    {
      title: '操作',
      key: 'action',
      render: (_: any, record: Document) => (
        <Space>
          <Tooltip title="查看详情">
            <Button
              type="text"
              icon={<EyeOutlined />}
              onClick={() => setPreviewDoc(record)}
            />
          </Tooltip>
          <Popconfirm
            title="确定要删除这个文档吗？"
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Tooltip title="删除">
              <Button type="text" danger icon={<DeleteOutlined />} />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">文档中心</h1>
          <p className="text-gray-600">上传和管理文档，系统将自动进行向量化和索引</p>
        </div>
        <Space>
          <Select
            placeholder="选择知识库"
            style={{ width: 200 }}
            value={selectedKB}
            onChange={setSelectedKB}
            allowClear
          >
            {knowledgeBases.map((kb) => (
              <Option key={kb.id} value={kb.id}>
                {kb.name}
              </Option>
            ))}
          </Select>
          <Button
            type="primary"
            icon={<UploadOutlined />}
            onClick={() => setUploadModalVisible(true)}
            disabled={!selectedKB}
            size="large"
          >
            上传文档
          </Button>
        </Space>
      </div>

      {/* 统计卡片 */}
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={6}>
          <Card>
            <Statistic
              title="文档总数"
              value={documents.length}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={6}>
          <Card>
            <Statistic
              title="已索引"
              value={documents.filter((d) => d.is_indexed).length}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={6}>
          <Card>
            <Statistic
              title="总大小"
              value={`${(documents.reduce((sum, d) => sum + d.file_size, 0) / 1024).toFixed(0)} KB`}
              prefix={<InboxOutlined />}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={6}>
          <Card>
            <Statistic
              title="总分块数"
              value={documents.reduce((sum, d) => sum + (d.chunk_count || 0), 0)}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#fa8c16' }}
            />
          </Card>
        </Col>
      </Row>

      {/* 文档列表 */}
      <Card>
        <Table
          columns={columns}
          dataSource={documents}
          rowKey="id"
          loading={loading}
          pagination={{
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 个文档`,
          }}
        />
      </Card>

      {/* 上传模态框 */}
      <Modal
        title="上传文档"
        open={uploadModalVisible}
        onCancel={() => setUploadModalVisible(false)}
        footer={null}
        width={600}
      >
        <div className="space-y-4">
          <div className="text-center text-gray-500">
            支持 PDF, DOCX, TXT, MD, HTML, JSON 格式
          </div>
          
          <Dragger {...uploadProps} disabled={uploading}>
            <p className="ant-upload-drag-icon">
              <InboxOutlined style={{ fontSize: 48, color: '#1890ff' }} />
            </p>
            <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
            <p className="ant-upload-hint">
              支持单个或批量上传。文件将自动进行文本提取和向量化处理
            </p>
          </Dragger>

          {uploading && (
            <div>
              <div className="flex justify-between mb-2">
                <span>处理中...</span>
                <span>{uploadProgress}%</span>
              </div>
              <Progress percent={uploadProgress} status="active" />
            </div>
          )}
        </div>
      </Modal>

      {/* 文档预览模态框 */}
      <Modal
        title="文档详情"
        open={!!previewDoc}
        onCancel={() => setPreviewDoc(null)}
        footer={null}
        width={800}
      >
        {previewDoc && (
          <div className="space-y-4">
            <div className="flex items-center space-x-3">
              {getFileIcon(previewDoc.file_type)}
              <h2 className="text-xl font-bold">{previewDoc.title}</h2>
            </div>
            
            <div className="grid grid-cols-2 gap-4">
              <div>
                <span className="text-gray-500">文件类型：</span>
                <Tag>{previewDoc.file_type}</Tag>
              </div>
              <div>
                <span className="text-gray-500">文件大小：</span>
                <span>{(previewDoc.file_size / 1024).toFixed(2)} KB</span>
              </div>
              <div>
                <span className="text-gray-500">分块数量：</span>
                <span>{previewDoc.chunk_count || 0}</span>
              </div>
              <div>
                <span className="text-gray-500">上传时间：</span>
                <span>{new Date(previewDoc.created_at).toLocaleString()}</span>
              </div>
            </div>

            <div>
              <h3 className="font-bold mb-2">文档内容预览</h3>
              <div className="bg-gray-50 p-4 rounded max-h-96 overflow-y-auto">
                <p className="whitespace-pre-wrap text-sm">{previewDoc.content.substring(0, 2000)}...</p>
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default DocumentPage;