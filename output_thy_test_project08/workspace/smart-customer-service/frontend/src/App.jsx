import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from 'antd'
import MainLayout from './components/Layout/MainLayout'
import ChatPage from './pages/ChatPage'
import KnowledgePage from './pages/KnowledgePage'
import DashboardPage from './pages/DashboardPage'

const { Content } = Layout

function App() {
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <MainLayout>
        <Content style={{ padding: '24px' }}>
          <Routes>
            <Route path='/' element={<Navigate to='/chat' replace />} />
            <Route path='/chat' element={<ChatPage />} />
            <Route path='/knowledge' element={<KnowledgePage />} />
            <Route path='/dashboard' element={<DashboardPage />} />
          </Routes>
        </Content>
      </MainLayout>
    </Layout>
  )
}

export default App