import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from 'antd'
import { useState } from 'react'
import LoginPage from '@/pages/LoginPage'
import ChatPage from '@/pages/ChatPage'
import KnowledgePage from '@/pages/KnowledgePage'
import DocumentsPage from '@/pages/DocumentsPage'
import AppLayout from '@/components/AppLayout'
import { useAuthStore } from '@/store/authStore'

const { Content } = Layout

function App() {
  const { isAuthenticated } = useAuthStore()
  const [loading, setLoading] = useState(false)

  if (loading) {
    return <div style={{ 
      display: 'flex', 
      justifyContent: 'center', 
      alignItems: 'center', 
      height: '100vh' 
    }}>
      加载中...
    </div>
  }

  return (
    <BrowserRouter>
      <Routes>
        <Route 
          path="/login" 
          element={isAuthenticated ? <Navigate to="/" replace /> : <LoginPage />} 
        />
        
        <Route path="/" element={
          isAuthenticated ? (
            <AppLayout>
              <Routes>
                <Route index element={<ChatPage />} />
                <Route path="knowledge" element={<KnowledgePage />} />
                <Route path="documents" element={<DocumentsPage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </AppLayout>
          ) : (
            <Navigate to="/login" replace />
          )
        } />
      </Routes>
    </BrowserRouter>
  )
}

export default App
