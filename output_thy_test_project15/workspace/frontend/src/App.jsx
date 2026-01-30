import React, { useState, useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from 'antd'
import Login from './pages/Login'
import Chat from './pages/Chat'
import KnowledgeBase from './pages/KnowledgeBase'
import AdminDashboard from './pages/AdminDashboard'
import GraphVisualization from './pages/GraphVisualization'
import { getToken } from './utils/auth'

const { Content } = Layout

function App() {
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [isAdmin, setIsAdmin] = useState(false)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = getToken()
    const userRole = localStorage.getItem('userRole')
    setIsAuthenticated(!!token)
    setIsAdmin(userRole === 'admin')
    setLoading(false)
  }, [])

  if (loading) {
    return <div style={{ textAlign: 'center', padding: '50px' }}>加载中...</div>
  }

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Content style={{ background: '#fff' }}>
        <Routes>
          <Route 
            path="/login" 
            element={!isAuthenticated ? <Login setIsAuthenticated={setIsAuthenticated} /> : <Navigate to="/chat" />} 
          />
          <Route 
            path="/chat" 
            element={isAuthenticated ? <Chat /> : <Navigate to="/login" />} 
          />
          <Route 
            path="/knowledge" 
            element={isAuthenticated ? <KnowledgeBase /> : <Navigate to="/login" />} 
          />
          <Route 
            path="/graph" 
            element={isAuthenticated ? <GraphVisualization /> : <Navigate to="/login" />} 
          />
          <Route 
            path="/admin" 
            element={isAuthenticated && isAdmin ? <AdminDashboard /> : <Navigate to="/login" />} 
          />
          <Route path="/" element={<Navigate to={isAuthenticated ? "/chat" : "/login"} />} />
        </Routes>
      </Content>
    </Layout>
  )
}

export default App