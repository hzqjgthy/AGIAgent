import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import { Layout, Menu } from 'antd';
import { MessageOutlined, FileOutlined } from '@ant-design/icons';
import HomePage from './pages/HomePage';
import DocumentsPage from './pages/DocumentsPage';

const { Header, Content } = Layout;

const App: React.FC = () => {
  const menuItems = [
    {
      key: '1',
      icon: <MessageOutlined />,
      label: <Link to="/">智能对话</Link>,
    },
    {
      key: '2',
      icon: <FileOutlined />,
      label: <Link to="/documents">文档管理</Link>,
    },
  ];

  return (
    <Router>
      <Layout className="min-h-screen">
        <Header className="bg-white shadow-sm">
          <div className="flex items-center">
            <div className="text-xl font-bold text-blue-600 mr-8">智能客服系统</div>
            <Menu theme="light" mode="horizontal" items={menuItems} className="flex-1 border-0" />
          </div>
        </Header>
        <Content>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/documents" element={<DocumentsPage />} />
          </Routes>
        </Content>
      </Layout>
    </Router>
  );
};

export default App;