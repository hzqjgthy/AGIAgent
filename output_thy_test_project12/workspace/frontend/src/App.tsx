import React, { useState, useEffect } from 'react';
import { Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { Layout, Menu, Button, Avatar, Dropdown, message, Spin } from 'antd';
import { 
  MessageOutlined, 
  DatabaseOutlined, 
  UserOutlined, 
  LogoutOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  RobotOutlined
} from '@ant-design/icons';
import LoginPage from './components/LoginPage';
import ChatInterface from './components/ChatInterface';
import KnowledgeBase from './components/KnowledgeBase';
import { authAPI } from './utils/api';
import './App.css';

const { Header, Content, Sider } = Layout;

const App: React.FC = () => {
  const [isLoggedIn, setIsLoggedIn] = useState(false);
  const [loading, setLoading] = useState(true);
  const [collapsed, setCollapsed] = useState(false);
  const [currentPage, setCurrentPage] = useState('chat');
  const navigate = useNavigate();

  useEffect(() => {
    // 检查登录状态
    const token = localStorage.getItem('token');
    if (token) {
      // 验证token是否有效
      authAPI.getCurrentUser()
        .then(() => {
          setIsLoggedIn(true);
        })
        .catch(() => {
          localStorage.removeItem('token');
          setIsLoggedIn(false);
        })
        .finally(() => {
          setLoading(false);
        });
    } else {
      setLoading(false);
    }
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('token');
    setIsLoggedIn(false);
    message.success('已安全退出');
    navigate('/login');
  };

  const menuItems = [
    {
      key: 'chat',
      icon: <MessageOutlined />,
      label: '智能对话',
      onClick: () => {
        setCurrentPage('chat');
        navigate('/');
      }
    },
    {
      key: 'knowledge',
      icon: <DatabaseOutlined />,
      label: '知识库管理',
      onClick: () => {
        setCurrentPage('knowledge');
        navigate('/knowledge');
      }
    }
  ];

  const userMenuItems = [
    {
      key: 'profile',
      icon: <UserOutlined />,
      label: '个人资料',
      onClick: () => message.info('个人资料功能开发中')
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      onClick: handleLogout,
      danger: true
    }
  ];

  // 如果未登录，显示登录页面
  if (!isLoggedIn) {
    if (loading) {
      return (
        <div style={{ 
          height: '100vh', 
          display: 'flex', 
          justifyContent: 'center', 
          alignItems: 'center',
          background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)'
        }}>
          <Spin size="large" tip="加载中..." />
        </div>
      );
    }
    return (
      <Routes>
        <Route path="/login" element={<LoginPage onLoginSuccess={() => setIsLoggedIn(true)} />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  // 已登录，显示主应用
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ 
        display: 'flex', 
        alignItems: 'center', 
        justifyContent: 'space-between',
        background: '#001529',
        padding: '0 24px',
        boxShadow: '0 2px 8px rgba(0,0,0,0.15)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center' }}>
          <RobotOutlined style={{ fontSize: '24px', color: '#667eea', marginRight: '12px' }} />
          <div style={{ 
            color: 'white', 
            fontSize: '20px', 
            fontWeight: 'bold',
            letterSpacing: '1px'
          }}>
            智能客服系统
          </div>
        </div>
        
        <Menu
          theme="dark"
          mode="horizontal"
          selectedKeys={[currentPage]}
          items={menuItems}
          style={{ 
            flex: 1, 
            maxWidth: '400px', 
            marginLeft: '48px',
            background: 'transparent',
            borderBottom: 'none'
          }}
        />
        
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
            <Button 
              type="text" 
              icon={<UserOutlined />}
              style={{ color: 'white' }}
            >
              用户中心
            </Button>
          </Dropdown>
        </div>
      </Header>
      
      <Content style={{ 
        padding: '24px',
        background: '#f0f2f5',
        overflow: 'auto'
      }}>
        <Routes>
          <Route path="/" element={<ChatInterface />} />
          <Route path="/knowledge" element={<KnowledgeBase />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Content>
    </Layout>
  );
};

export default App;