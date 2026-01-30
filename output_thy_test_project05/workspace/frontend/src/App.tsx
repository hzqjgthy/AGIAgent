import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from 'antd'
import { useChatStore } from './store/chatStore'

// 页面组件
import LoginPage from './pages/LoginPage'
import ChatPage from './pages/ChatPage'
import DashboardPage from './pages/DashboardPage'
import DocumentPage from './pages/DocumentsPage'
import KnowledgeGraphPage from './pages/KnowledgeGraphPage'
import AnalyticsPage from './pages/AnalyticsPage'

const { Content } = Layout

const App: React.FC = () => {
  const isAuthenticated = !!localStorage.getItem('access_token')

  return (
    <Layout className="min-h-screen">
      <Content>
        <Routes>
          {/* 公开路由 */}
          <Route path="/login" element={<LoginPage />} />
          
          {/* 受保护的路由 */}
          {isAuthenticated ? (
            <>
              <Route path="/" element={<Navigate to="/chat" replace />} />
              <Route path="/chat" element={<ChatPage />} />
              <Route path="/documents" element={<DocumentPage />} />
              <Route path="/knowledge-graph" element={<KnowledgeGraphPage />} />
              <Route path="/analytics" element={<AnalyticsPage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
            </>
          ) : (
            <Route path="*" element={<Navigate to="/login" replace />} />
          )}
          
          {/* 404 页面 */}
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </Content>
    </Layout>
  )
}

export default App