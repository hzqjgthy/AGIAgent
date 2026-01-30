import React, { useState, useEffect } from 'react';
import { Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { Layout, ConfigProvider, theme } from 'antd';
import LoginPage from './pages/LoginPage';
import ChatPage from './pages/ChatPage';
import DocumentsPage from './pages/DocumentsPage';
import DashboardPage from './pages/DashboardPage';
import './App.css';

const { Content } = Layout;

interface User {
  id: number;
  username: string;
  email: string;
  full_name?: string;
}

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    // 检查本地存储的用户信息
    const storedUser = localStorage.getItem('user');
    const token = localStorage.getItem('access_token');
    
    if (storedUser && token) {
      try {
        setUser(JSON.parse(storedUser));
      } catch (error) {
        console.error('解析用户信息失败:', error);
        localStorage.removeItem('user');
        localStorage.removeItem('access_token');
      }
    }
    
    setLoading(false);
  }, []);

  const handleLogin = (userData: User, token: string) => {
    setUser(userData);
    localStorage.setItem('user', JSON.stringify(userData));
    localStorage.setItem('access_token', token);
    navigate('/chat');
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('user');
    localStorage.removeItem('access_token');
    navigate('/login');
  };

  if (loading) {
    return (
      <div style={{ 
        display: 'flex', 
        justifyContent: 'center', 
        alignItems: 'center', 
        height: '100vh',
        fontSize: '18px',
        color: '#1890ff'
      }}>
        加载中...
      </div>
    );
  }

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
      <Layout className="app-layout">
        <Content className="app-content">
          <Routes>
            {/* 公开路由 */}
            <Route 
              path="/login" 
              element={
                user ? (
                  <Navigate to="/chat" replace />
                ) : (
                  <LoginPage onLogin={handleLogin} />
                )
              } 
            />

            {/* 受保护的路由 */}
            <Route
              path="/chat"
              element={
                user ? (
                  <ChatPage user={user} onLogout={handleLogout} />
                ) : (
                  <Navigate to="/login" replace />
                )
              }
            />

            <Route
              path="/documents"
              element={
                user ? (
                  <DocumentsPage user={user} onLogout={handleLogout} />
                ) : (
                  <Navigate to="/login" replace />
                )
              }
            />

            <Route
              path="/dashboard"
              element={
                user ? (
                  <DashboardPage user={user} onLogout={handleLogout} />
                ) : (
                  <Navigate to="/login" replace />
                )
              }
            />

            {/* 默认路由 */}
            <Route
              path="/"
              element={
                user ? (
                  <Navigate to="/chat" replace />
                ) : (
                  <Navigate to="/login" replace />
                )
              }
            />

            {/* 404路由 */}
            <Route
              path="*"
              element={
                <div style={{ 
                  textAlign: 'center', 
                  padding: '100px 0',
                  fontSize: '18px',
                  color: '#999'
                }}>
                  <h2>404</h2>
                  <p>页面不存在</p>
                </div>
              }
            />
          </Routes>
        </Content>
      </Layout>
    </ConfigProvider>
  );
}

export default App;