import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, Layout, Menu } from 'react-router-dom';
import { MessageOutlined, DatabaseOutlined, LogoutOutlined } from '@ant-design/icons';
import { Button, ConfigProvider, theme } from 'antd';
import LoginPage from './components/LoginPage';
import ChatInterface from './components/ChatInterface';
import KnowledgeBase from './components/KnowledgeBase';
import './App.css';

const { Header, Content } = Layout;

const App: React.FC = () => {
  const token = localStorage.getItem('token');
  const isLoggedIn = !!token;

  const handleLogout = () => {
    localStorage.removeItem('token');
    window.location.href = '/login';
  };

  if (!isLoggedIn) {
    return (
      <Router>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </Router>
    );
  }

  const menuItems = [
    {
      key: '/',
      icon: <MessageOutlined />,
      label: '智能对话',
    },
    {
      key: '/knowledge',
      icon: <DatabaseOutlined />,
      label: '知识库管理',
    },
  ];

  return (
    <ConfigProvider
      theme={{
        algorithm: theme.defaultAlgorithm,
        token: {
          colorPrimary: '#1890ff',
          borderRadius: 8,
        },
      }}
    >
      <Router>
        <Layout style={{ minHeight: '100vh' }}>
          <Header
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              background: '#fff',
              borderBottom: '1px solid #e8e8e8',
              padding: '0 24px',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center' }}>
              <div style={{ fontSize: '20px', fontWeight: 'bold', marginRight: '48px' }}>
                🤖 智能客服系统
              </div>
              <Menu
                mode="horizontal"
                items={menuItems}
                style={{ flex: 1, border: 'none' }}
                onClick={({ key }) => (window.location.href = key)}
              />
            </div>
            <Button
              type="text"
              icon={<LogoutOutlined />}
              onClick={handleLogout}
              danger
            >
              退出登录
            </Button>
          </Header>
          <Content style={{ overflow: 'hidden' }}>
            <Routes>
              <Route path="/" element={<ChatInterface />} />
              <Route path="/knowledge" element={<KnowledgeBase />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Content>
        </Layout>
      </Router>
    </ConfigProvider>
  );
};

export default App;