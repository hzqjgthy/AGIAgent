import { Link, useLocation } from 'react-router-dom'
import './Layout.css'

function Layout({ children }) {
  const location = useLocation()
  
  const navItems = [
    { path: '/chat', label: '智能对话', icon: '💬' },
    { path: '/documents', label: '文档管理', icon: '📄' },
    { path: '/knowledge-graph', label: '知识图谱', icon: '🕸️' }
  ]
  
  return (
    <div className="layout">
      <header className="header">
        <div className="header-content">
          <h1 className="logo">🤖 智能客服系统</h1>
          <nav className="nav">
            {navItems.map(item => (
              <Link
                key={item.path}
                to={item.path}
                className={`nav-item ${location.pathname === item.path ? 'active' : ''}`}
              >
                <span className="nav-icon">{item.icon}</span>
                <span className="nav-label">{item.label}</span>
              </Link>
            ))}
          </nav>
        </div>
      </header>
      <main className="main">
        {children}
      </main>
    </div>  )
}

export default Layout