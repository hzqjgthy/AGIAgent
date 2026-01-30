import React, { useState, useEffect, useRef } from 'react'
import { Card, Input, Button, Space, Tag, Switch, message, Spin, Typography, Divider } from 'antd'
import { SendOutlined, LoadingOutlined, RobotOutlined, UserOutlined } from '@ant-design/icons'
import { WebSocketService } from '../services/websocket'

const { TextArea } = Input
const { Text, Paragraph } = Typography

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  metadata?: any
}

const ChatPage: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([])
  const [inputValue, setInputValue] = useState('')
  const [loading, setLoading] = useState(false)
  const [useGraphRAG, setUseGraphRAG] = useState(false)
  const [connected, setConnected] = useState(false)
  const wsRef = useRef<WebSocketService | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    // 初始化WebSocket连接
    wsRef.current = new WebSocketService('ws://localhost:8000/ws/chat/client_' + Date.now())
    
    wsRef.current.onConnect = () => {
      setConnected(true)
      message.success('已连接到智能客服系统')
    }
    
    wsRef.current.onMessage = (data: any) => {
      if (data.type === 'response') {
        const assistantMessage: Message = {
          id: Date.now().toString(),
          role: 'assistant',
          content: data.data.response,
          timestamp: new Date().toISOString(),
          metadata: data.data
        }
        setMessages(prev => [...prev, assistantMessage])
        setLoading(false)
      } else if (data.type === 'system') {
        message.info(data.message)
      }
    }
    
    wsRef.current.onDisconnect = () => {
      setConnected(false)
      message.warning('与服务器断开连接')
    }
    
    wsRef.current.onError = (error: any) => {
      message.error('连接错误')
      console.error(error)
    }
    
    wsRef.current.connect()
    
    // 添加欢迎消息
    setMessages([
      {
        id: 'welcome',
        role: 'assistant',
        content: '您好！我是智能客服助手，基于RAG和GraphRAG技术。我可以帮您解答问题、提供产品信息、处理订单查询等。请问有什么可以帮助您的？',
        timestamp: new Date().toISOString()
      }
    ])
    
    return () => {
      if (wsRef.current) {
        wsRef.current.disconnect()
      }
    }
  }, [])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const handleSend = async () => {
    if (!inputValue.trim() || loading || !connected) {
      return
    }

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: inputValue,
      timestamp: new Date().toISOString()
    }

    setMessages(prev => [...prev, userMessage])
    setInputValue('')
    setLoading(true)

    try {
      if (wsRef.current) {
        wsRef.current.send({
          message: userMessage.content,
          use_graphrag: useGraphRAG
        })
      }
    } catch (error) {
      message.error('发送消息失败')
      setLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <Card
        title='智能对话'
        extra={
          <Space>
            <Text type='secondary'>连接状态:</Text>
            <Tag color={connected ? 'success' : 'error'}>
              {connected ? '已连接' : '未连接'}
            </Tag>
            <Divider type='vertical' />
            <Text>使用GraphRAG:</Text>
            <Switch 
              checked={useGraphRAG} 
              onChange={setUseGraphRAG}
              disabled={loading}
            />
          </Space>
        }
        style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
        bodyStyle={{ flex: 1, display: 'flex', flexDirection: 'column', padding: 0 }}
      >
        <div style={{ 
          flex: 1, 
          overflowY: 'auto', 
          padding: '16px',
          backgroundColor: '#fafafa'
        }}>
          {messages.map((msg) => (
            <div
              key={msg.id}
              style={{
                marginBottom: '16px',
                display: 'flex',
                justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start'
              }}
            >
              <div style={{ 
                maxWidth: '70%',
                display: 'flex',
                flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
                alignItems: 'flex-start',
                gap: '8px'
              }}>
                <div style={{
                  width: '32px',
                  height: '32px',
                  borderRadius: '50%',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  backgroundColor: msg.role === 'user' ? '#1890ff' : '#52c41a',
                  color: 'white'
                }}>
                  {msg.role === 'user' ? <UserOutlined /> : <RobotOutlined />}
                </div>
                <div>
                  <div style={{
                    padding: '12px',
                    borderRadius: '8px',
                    backgroundColor: msg.role === 'user' ? '#1890ff' : 'white',
                    color: msg.role === 'user' ? 'white' : 'black',
                    boxShadow: '0 1px 2px rgba(0,0,0,0.1)'
                  }}>
                    <Paragraph style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                      {msg.content}
                    </Paragraph>
                  </div>
                  {msg.metadata && (
                    <div style={{ marginTop: '4px' }}>
                      <Tag color='blue' style={{ fontSize: '11px' }}>
                        {msg.metadata.approach}
                      </Tag>
                      {msg.metadata.sources && msg.metadata.sources.length > 0 && (
                        <Tag color='green' style={{ fontSize: '11px' }}>
                          {msg.metadata.sources.length} 个来源
                        </Tag>
                      )}
                      {msg.metadata.entities_found > 0 && (
                        <Tag color='purple' style={{ fontSize: '11px' }}>
                          {msg.metadata.entities_found} 个实体
                        </Tag>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
          
          {loading && (
            <div style={{ display: 'flex', gap: '8px', padding: '16px' }}>
              <Spin indicator={<LoadingOutlined spin />} />
              <Text type='secondary'>正在思考中...</Text>
            </div>
          )}
          
          <div ref={messagesEndRef} />
        </div>
        
        <div style={{ 
          borderTop: '1px solid #f0f0f0', 
          padding: '16px',
          backgroundColor: 'white'
        }}>
          <Space.Compact style={{ width: '100%' }}>
            <TextArea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder='输入您的问题... (Shift+Enter换行, Enter发送)'
              autoSize={{ minRows: 2, maxRows: 6 }}
              disabled={!connected || loading}
            />
            <Button
              type='primary'
              icon={<SendOutlined />}
              onClick={handleSend}
              disabled={!connected || loading || !inputValue.trim()}
              style={{ height: 'auto' }}
            >
              发送
            </Button>
          </Space.Compact>
        </div>
      </Card>
    </div>
  )
}

export default ChatPage