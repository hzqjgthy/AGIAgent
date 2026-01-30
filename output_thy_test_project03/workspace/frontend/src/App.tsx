import React, { useState } from 'react'
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom'
import { Layout, Menu, Button } from 'antd'
import { MessageOutlined, DatabaseOutlined, DashboardOutlined } from '@ant-design/icons'
import ChatPage from './pages/ChatPage'
import KnowledgePage from './pages/KnowledgePage'
import AdminPage from './pages/AdminPage'
import './App.css'

const { Header, Sider, Content } = Layout

const App: React.FC = () => {
  const [collapsed, setCollapsed] = useState(false)
  const [selectedKey, setSelectedKey] = useState('chat')

  const menuItems = [
    {
      key: 'chat',
      icon: <MessageOutlined />,
      label: <Link to='/chat'>智能对话</Link>,
    },
    {
      key: 'knowledge',
      icon: <DatabaseOutlined />,
      label: <Link to='/knowledge'>知识库管理</Link>,
    },
    {
      key: 'admin',
      icon: <DashboardOutlined />,
      label: <Link to='/admin'>系统管理</Link>,
    },
  ]

  return (
    <Router>
      <Layout style={{ minHeight: '100vh' }}>
        <Sider collapsible collapsed={collapsed} onCollapse={setCollapsed}>
          <div style={{ 
            height: 32, 
            margin: 16, 
            background: 'rgba(255, 255, 255, 0.2)',
            borderRadius: 6,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: 'white',
            fontWeight: 'bold'
          }}>
            {collapsed ? 'CS' : '智能客服'}
          </div>
          <Menu
            theme='dark'
            selectedKeys={[selectedKey]}
            mode='inline'
            items={menuItems}
            onClick={({ key }) => setSelectedKey(key)}
          />
        </Sider>
        <Layout>
          <Header style={{ 
            padding: 0, 
            background: '#fff',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            paddingRight: 24
          }}>
            <div style={{ paddingLeft: 24, fontSize: 18, fontWeight: 'bold' }}>
              智能客服系统 - RAG + GraphRAG
            </div>
            <Button type='primary'>用户中心</Button>
          </Header>
          <Content style={{ margin: '16px' }}>
            <div style={{ 
              padding: 24, 
              minHeight: 360, 
              background: '#fff',
              borderRadius: 8 
            }}>
              <Routes>
                <Route path='/' element={<ChatPage />} />
                <Route path='/chat' element={<ChatPage />} />
                <Route path='/knowledge' element={<KnowledgePage />} />
                <Route path='/admin' element={<AdminPage />} />
              </Routes>
            </div>
          </Content>
        </Layout>
      </Layout>
    </Router>
  )
}

export default App