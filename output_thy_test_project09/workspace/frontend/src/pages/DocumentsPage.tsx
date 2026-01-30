import React, { useState, useEffect } from 'react';
import {
  Layout,
  Upload,
  Button,
  Card,
  List,
  Tag,
  Space,
  message,
  Modal,
  Switch,
  Progress,
  Empty,
  Popconfirm
} from 'antd';
import {
  UploadOutlined,
  FileTextOutlined,
  DeleteOutlined,
  ReloadOutlined,
  InboxOutlined,
  LogoutOutlined,
  HomeOutlined
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import type { UploadProps } from 'antd';
import { documentAPI } from '../services/api';
import type { DocumentsPageProps, Document } from '../types';

const { Content } = Layout;
const { Dragger } = Upload;

const DocumentsPage: React.FC<DocumentsPageProps> = ({ user, onLogout }) => {
  const navigate = useNavigate();
  const [documents, setDocuments] = useState<Document[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [useGraphRAG, setUseGraphRAG] = useState(false);

  useEffect(() => {
    loadDocuments();
  }, []);

  const loadDocuments = async () => {
    setLoading(true);
    try {
      const response = await documentAPI.getDocuments({ limit: 100 });
      setDocuments(response.data);
    } catch (error: any) {
      console.error('加载文档失败:', error);
      message.error('加载文档失败');
    } finally {
      setLoading(false);
    }
  };

  const handleUpload: UploadProps['customRequest'] = async (options) => {
    const { file, onSuccess, onError } = options;
    setUploading(true);
    setUploadProgress(0);

    try {
      // 模拟上传进度
      const progressInterval = setInterval(() => {
        setUploadProgress((prev) => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + 10;
        });
      }, 200);

      const response = await documentAPI.uploadDocument(file as File, useGraphRAG);
      
      clearInterval(progressInterval);
      setUploadProgress(100);
      
      message.success(`文档 "${(file as File).name}" 上传成功`);
      onSuccess?.(response.data);
      
      await loadDocuments();
    } catch (error: any) {
      console.error('上传失败:', error);
      message.error(error.response?.data?.detail || '上传失败');
      onError?.(error as Error);
    } finally {
      setTimeout(() => {
        setUploading(false);
        setUploadProgress(0);
      }, 1000);
    }
  };

  const handleDelete = async (documentId: number) => {
    try {
      await documentAPI.deleteDocument(documentId);
      message.success('删除成功');
      await loadDocuments();
    } catch (error: any) {
      console.error('删除失败:', error);
      message.error('删除失败');
    }
  };

  const handleReprocess = async (documentId: number) => {
    try {
      await documentAPI.reprocessDocument(documentId, useGraphRAG);
      message.success('重新处理成功');
      await loadDocuments();
    } catch (error: any) {
      console.error('重新处理失败:', error);
      message.error('重新处理失败');
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed': return 'success';
      case 'processing': return 'processing';
      case 'pending': return 'warning';
      case 'failed': return 'error';
      default: return 'default';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'completed': return '已完成';
      case 'processing': return '处理中';
      case 'pending': return '待处理';
      case 'failed': return '失败';
      default: return status;
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
  };

  return (
    <Content style={{ background: '#f0f2f5', minHeight: '100vh' }}>
      {/* 顶部导航栏 */}
      <div style={{
        background: '#001529',
        padding: '0 24px',
        height: 64,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginBottom: 24
      }}>
        <div style={{ color: 'white', fontSize: 20, fontWeight: 600 }}>
          🤖 智能客服系统
        </div>
        <Space>
          <Button
            type="text"
            icon={<HomeOutlined />}
            onClick={() => navigate('/chat')}
            style={{ color: 'rgba(255,255,255,0.85)' }}
          >
            对话
          </Button>
          <Button
            type="text"
            danger
            icon={<LogoutOutlined />}
            onClick={onLogout}
            style={{ color: 'rgba(255,255,255,0.85)' }}
          >
            退出
          </Button>
        </Space>
      </div>

      <div style={{ padding: '0 24px', paddingBottom: 24 }}>
        {/* 上传区域 */}
        <Card
          title="上传文档"
          style={{ marginBottom: 24 }}
        >
          <Space direction="vertical" style={{ width: '100%' }} size="large">
            <div>
              <span style={{ marginRight: 16 }}>启用知识图谱 (GraphRAG):</span>
              <Switch
                checked={useGraphRAG}
                onChange={setUseGraphRAG}
                checkedChildren="开"
                unCheckedChildren="关"
              />
            </div>

            <Dragger
              customRequest={handleUpload}
              multiple={false}
              disabled={uploading}
              accept=".txt,.md,.pdf,.docx,.csv"
              showUploadList={false}
            >
              <p className="ant-upload-drag-icon">
                <InboxOutlined style={{ fontSize: 48, color: '#1890ff' }} />
              </p>
              <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
              <p className="ant-upload-hint">
                支持 TXT、MD、PDF、DOCX、CSV 格式，最大 10MB
              </p>
            </Dragger>

            {uploading && (
              <div>
                <Progress percent={uploadProgress} status="active" />
                <p style={{ color: '#8c8c8c', marginTop: 8 }}>
                  正在上传并处理文档...
                </p>
              </div>
            )}
          </Space>
        </Card>

        {/* 文档列表 */}
        <Card
          title="文档库"
          extra={
            <Button
              icon={<ReloadOutlined />}
              onClick={loadDocuments}
              loading={loading}
            >
              刷新
            </Button>
          }
        >
          {documents.length === 0 ? (
            <Empty
              description="暂无文档"
              style={{ padding: 60 }}
            />
          ) : (
            <List
              loading={loading}
              grid={{
                gutter: 16,
                xs: 1,
                sm: 2,
                md: 3,
                lg: 4,
                xl: 4,
                xxl: 4,
              }}
              dataSource={documents}
              renderItem={(doc) => (
                <List.Item>
                  <Card
                    hoverable
                    style={{ height: '100%' }}
                    bodyStyle={{ display: 'flex', flexDirection: 'column', height: '100%' }}
                  >
                    <div style={{ marginBottom: 16 }}>
                      <FileTextOutlined style={{ fontSize: 32, color: '#1890ff' }} />
                    </div>
                    
                    <div style={{ flex: 1 }}>
                      <div
                        style={{
                          fontWeight: 500,
                          marginBottom: 8,
                          wordBreak: 'break-all',
                          display: '-webkit-box',
                          WebkitLineClamp: 2,
                          WebkitBoxOrient: 'vertical',
                          overflow: 'hidden'
                        }}
                      >
                        {doc.filename}
                      </div>
                      
                      <Space direction="vertical" size={4} style={{ width: '100%', marginBottom: 12 }}>
                        <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                          大小: {formatFileSize(doc.file_size)}
                        </div>
                        <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                          块数: {doc.chunk_count || 0}
                        </div>
                        <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                          上传: {new Date(doc.created_at).toLocaleString()}
                        </div>
                      </Space>

                      <Tag color={getStatusColor(doc.status)}>
                        {getStatusText(doc.status)}
                      </Tag>
                    </div>

                    <Space style={{ width: '100%', marginTop: 12 }}>
                      <Button
                        size="small"
                        icon={<ReloadOutlined />}
                        onClick={() => handleReprocess(doc.id)}
                        disabled={doc.status === 'processing'}
                      >
                        重处理
                      </Button>
                      <Popconfirm
                        title="确认删除"
                        description="确定要删除这个文档吗？"
                        onConfirm={() => handleDelete(doc.id)}
                        okText="确定"
                        cancelText="取消"
                      >
                        <Button
                          size="small"
                          danger
                          icon={<DeleteOutlined />}
                        >
                          删除
                        </Button>
                      </Popconfirm>
                    </Space>
                  </Card>
                </List.Item>
              )}
            />
          )}
        </Card>
      </div>
    </Content>
  );
};

export default DocumentsPage;