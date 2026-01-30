import React from 'react';
import { Layout, Button } from 'antd';
import { ArrowLeftOutlined } from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { useSelector, useDispatch } from 'react-redux';
import { logout } from '../services/slices/authSlice';
import DocumentManager from '../components/DocumentManager';
import './DocumentPage.css';

const { Header, Content } = Layout;

const DocumentPage = () => {
  const navigate = useNavigate();
  const dispatch = useDispatch();
  const { user } = useSelector((state) => state.auth);

  const handleLogout = () => {
    dispatch(logout());
    navigate('/auth');
  };

  return (
    <Layout className="document-page">
      <Header className="document-header">
        <div className="header-left">
          <Button
            type="text"
            icon={<ArrowLeftOutlined />}
            onClick={() => navigate('/chat')}
            className="back-button"
          >
            返回对话
          </Button>
          <h2>知识库管理</h2>
        </div>
        <div className="header-right">
          <span className="user-info">{user?.username}</span>
          <Button type="link" onClick={handleLogout}>
            退出登录
          </Button>
        </div>
      </Header>

      <Content className="document-content">
        <DocumentManager />
      </Content>
    </Layout>
  );
};

export default DocumentPage;