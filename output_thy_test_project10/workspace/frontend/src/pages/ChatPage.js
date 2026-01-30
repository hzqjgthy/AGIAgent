import React, { useState } from 'react';
import { Layout, Button, Drawer } from 'antd';
import { MenuOutlined } from '@ant-design/icons';
import { useSelector, useDispatch } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import ChatInterface from '../components/ChatInterface';
import ConversationList from '../components/ConversationList';
import { logout } from '../services/slices/authSlice';
import { resetChat } from '../services/slices/chatSlice';
import './ChatPage.css';

const { Sider, Content, Header } = Layout;

const ChatPage = () => {
  const [collapsed, setCollapsed] = useState(true);
  const [drawerVisible, setDrawerVisible] = useState(false);
  const { user } = useSelector((state) => state.auth);
  const dispatch = useDispatch();
  const navigate = useNavigate();

  const handleLogout = () => {
    dispatch(logout());
    dispatch(resetChat());
    navigate('/auth');
  };

  const toggleSidebar = () => {
    setCollapsed(!collapsed);
    setDrawerVisible(!drawerVisible);
  };

  return (
    <Layout className="chat-page">
      <Sider
        width={300}
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        className="chat-sidebar"
        trigger={null}
        breakpoint="lg"
        collapsedWidth={0}
      >
        <ConversationList collapsed={collapsed} />
      </Sider>

      <Drawer
        placement="left"
        closable={false}
        onClose={toggleSidebar}
        visible={drawerVisible}
        width={300}
        className="sidebar-drawer"
      >
        <ConversationList collapsed={false} />
      </Drawer>

      <Layout className="chat-layout">
        <Header className="chat-header">
          <div className="header-left">
            <Button
              type="text"
              icon={<MenuOutlined />}
              onClick={toggleSidebar}
              className="menu-button"
            />
            <h2>智能客服系统</h2>
          </div>
          <div className="header-right">
            <span className="user-info">{user?.username}</span>
            <Button type="link" onClick={handleLogout}>
              退出登录
            </Button>
            <Button
              type="primary"
              onClick={() => navigate('/documents')}
              style={{ marginLeft: 8 }}
            >
              知识库管理
            </Button>
          </div>
        </Header>

        <Content className="chat-content">
          <ChatInterface />
        </Content>
      </Layout>
    </Layout>
  );
};

export default ChatPage;