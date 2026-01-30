import React, { useState, useRef, useEffect } from 'react'
import { 
  Card, 
  Input, 
  Button, 
  List, 
  Typography, 
  Space, 
  Tag, 
  Switch,
  message,
  Spin
} from 'antd'
import { SendOutlined, RobotOutlined, UserOutlined } from '@ant-design/icons'
import { chatApi } from '../services/chatApi'

const { TextArea } = Input
const { Text, Paragraph } = Typography

const ChatPage = () => {
  const [messages, setMessages] = useState([])
  const [inputValue, setInputValue] = useState('')
  const [sessionId, setSessionId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [useGraphRAG, setUseGraphRAG] = useState(false)
  const messagesEndRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const handleSend = async () => {
    if (!inputValue.trim()) {
      message.warning('请输入消息内容')
      return
    }

    const userMessage = {
      role: 'user',
      content: inputValue,
      timestamp: new Date().toISOString()
    }

    setMessages(prev => [...prev, userMessage])
    setInputValue('')
    setLoading(true)

    try {
      const response = await chatApi.sendMessage({
        message: inputValue,
        session_id: sessionId,
        use_graphrag: useGraphRAG
      })

      setSessionId(response.session_id)

      const assistantMessage = {
        role: 'assistant',
        content: response.content,
        sources: response.sources,
        graph_context: response.graph_context,
        timestamp: response.created_at
      }

      setMessages(prev => [...prev, assistantMessage])
    } catch (error) {
      message.error('发送消息失败: ' + error.message)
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
    <div style={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column' }}>
      <Card 
        style={{ 
          flex: 1, 
          marginBottom: 16,
          overflow: 'auto',
          background: '#f5f5f5'
        }}
        bodyStyle={{ padding: 16 }}
      >
        {messages.length === 0 ? (
          <div style={{ 
            textAlign: 'center', 
            marginTop: '20vh',
            color: '#999'
          }}>
            <RobotOutlined style={{ fontSize: 64, marginBottom: 16 }} />
            <p>欢迎使用智能客服系统</p>
            <p>请输入您的问题，我将为您提供专业的解答</p>
          </div>
        ) : (
          <List
            dataSource={messages}
            renderItem={(msg) => (
              <div key={msg.timestamp} style={{ marginBottom: 16 }}>
                {msg.role === 'user' ? (
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ 
                      display: 'inline-block',
                      maxWidth: '60%',
                      background: '#1890ff',
                      color: '#fff',
                      padding: '12px 16px',
                      borderRadius: '12px 12px 0 12px'
                    }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                        <UserOutlined />
                        <Text style={{ color: '#fff', fontWeight: 'bold' }}>用户</Text>
                      </div>
                      <Paragraph style={{ 
                        color: '#fff', 
                        margin: 0,
                        whiteSpace: 'pre-wrap'
                      }}>
                        {msg.content}
                      </Paragraph>
                    </div>
                  </div>
                ) : (
                  <div>
                    <div style={{ 
                      display: 'inline-block',
                      maxWidth: '60%',
                      background: '#fff',
                      padding: '12px 16px',
                      borderRadius: '12px 12px 12px 0',
                      boxShadow: '0 2px 8px rgba(0,0,0,0.1)'
                    }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                        <RobotOutlined style={{ color: '#1890ff' }} />
                        <Text style={{ color: '#1890ff', fontWeight: 'bold' }}>
                          智能助手
                        </Text>
                        {msg.graph_context && (
                          <Tag color='purple'>GraphRAG</Tag>
                        )}
                      </div>
                      <Paragraph style={{ 
                        margin: 0,
                        whiteSpace: 'pre-wrap',
                        lineHeight: 1.8
                      }}>
                        {msg.content}
                      </Paragraph>
                      {msg.sources && msg.sources.length > 0 && (
                        <div style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid #f0f0f0' }}>
                          <Text type='secondary' style={{ fontSize: 12 }}>
                            引用 {msg.sources.length} 个相关文档
                          </Text>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}
          />
        )}
        <div ref={messagesEndRef} />
      </Card>

      <Card>
        <Space direction='vertical' style={{ width: '100%' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Text>启用知识图谱增强</Text>
            <Switch 
              checked={useGraphRAG} 
              onChange={setUseGraphRAG}
              checkedChildren='开启'
              unCheckedChildren='关闭'
            />
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            <TextArea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder='请输入您的问题...'
              autoSize={{ minRows: 2, maxRows: 6 }}
              disabled={loading}
            />
            <Button 
              type='primary' 
              icon={loading ? <Spin size='small' /> : <SendOutlined />}
              onClick={handleSend}
              disabled={loading || !inputValue.trim()}
              style={{ height: 'auto' }}
            >
              发送
            </Button>
          </div>
        </Space>
      </Card>
    </div>
  )
}

export default ChatPage