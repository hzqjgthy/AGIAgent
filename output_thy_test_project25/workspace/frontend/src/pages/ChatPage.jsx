import { useState, useEffect, useRef } from 'react'
import { chatService } from '../services/api'
import './ChatPage.css'

function ChatPage() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [sessionId, setSessionId] = useState(null)
  const messagesEndRef = useRef(null)
  
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])
  
  const handleSend = async () => {
    if (!input.trim() || loading) return
    
    const userMessage = input
    setInput('')
    
    // 添加用户消息到界面
    setMessages(prev => [...prev, { role: 'user', content: userMessage }])
    setLoading(true)
    
    try {
      const response = await chatService.sendMessage({
        query: userMessage,
        session_id: sessionId,
        use_rag: true,
        use_graph: true
      })
      
      // 添加助手回复
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: response.response,
        sources: response.sources
      }])
      
      // 更新会话ID
      setSessionId(response.session_id)
      
    } catch (error) {
      console.error('发送消息失败:', error)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: '抱歉，发生了错误，请稍后重试。'
      }])
    } finally {
      setLoading(false)
    }
  }
  
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }
  
  return (
    <div className="chat-page">
      <div className="chat-header">
        <h2>💬 智能对话</h2>
        <p>基于RAG和GraphRAG的智能客服系统</p>
      </div>
      
      <div className="chat-messages">
        {messages.length === 0 ? (
          <div className="welcome-message">
            <h3>👋 欢迎使用智能客服系统</h3>
            <p>我可以帮您：</p>
            <ul>
              <li>📚 回答知识库相关问题</li>
              <li>🔍 进行智能检索</li>
              <li>🕸️ 利用知识图谱推理</li>
              <li>💬 支持多轮对话</li>
            </ul>
            <p>请开始您的提问吧！</p>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <div key={idx} className={`message ${msg.role}`}>
              <div className="message-content">
                <div className="message-role">
                  {msg.role === 'user' ? '👤 您' : '🤖 客服'}
                </div>
                <div className="message-text">{msg.content}</div>
                {msg.sources && msg.sources.length > 0 && (
                  <div className="message-sources">
                    <strong>来源：</strong>
                    {msg.sources.map((source, sIdx) => (
                      <div key={sIdx} className="source-item">
                        {source.type === 'graph' ? (
                          <span>🕸️ 知识图谱 ({source.count}个实体)</span>
                        ) : (
                          <span>📄 {source.metadata?.source || '未知来源'} (相关度: {(source.score * 100).toFixed(0)}%)</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        {loading && (
          <div className="message assistant">
            <div className="message-content">
              <div className="message-role">🤖 客服</div>
              <div className="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
      
      <div className="chat-input">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="输入您的问题..."
          rows={2}
          disabled={loading}
        />
        <button 
          className="send-button" 
          onClick={handleSend}
          disabled={loading || !input.trim()}
        >
          发送
        </button>
      </div>
    </div>  )
}

export default ChatPage