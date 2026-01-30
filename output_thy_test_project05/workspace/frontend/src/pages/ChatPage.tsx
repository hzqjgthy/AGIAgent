import React, { useState, useRef, useEffect } from 'react'
import { Input, Button, Switch, Tag, Space, Tooltip, Card, Avatar, message, Drawer } from 'antd'
import { SendOutlined, RobotOutlined, UserOutlined, InfoCircleOutlined, SettingOutlined } from '@ant-design/icons'
import { useChatStore } from '../store/chatStore'
import { chatAPI } from '../services/api'
import ReactMarkdown from 'react-markdown'
import dayjs from 'dayjs'

const ChatPage: React.FC = () => {
  const [inputValue, setInputValue] = useState('')
  const [settingsVisible, setSettingsVisible] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  
  const {
    messages,
    isLoading,
    error,
    useRAG,
    useGraphRAG,
    addMessage,
    updateLastMessage,
    setLoading,
    setError,
    toggleRAG,
    toggleGraphRAG,
  } = useChatStore()

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const handleSend = async () => {
    if (!inputValue.trim()) return

    const userMessage = inputValue.trim()
    setInputValue('')

    addMessage({
      role: 'user',
      content: userMessage,
    })

    addMessage({
      role: 'assistant',
      content: '',
    })

    setLoading(true)
    setError(null)

    try {
      const response = await chatAPI.sendMessage(userMessage, useRAG, useGraphRAG)
      
      updateLastMessage(response.answer, {
        rag_used: response.rag_used || false,
        graphrag_used: response.graphrag_used || false,
        sources: response.sources || [],
        confidence: response.confidence || 0,
        intent: response.intent || 'unknown',
      })
    } catch (err: any) {
      setError(err.message || '发送消息失败')
      updateLastMessage('抱歉，我遇到了一些问题。请稍后再试。')
      message.error('发送消息失败')
    } finally {
      setLoading(false)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const clearChat = () => {
    useChatStore.getState().clearMessages()
    message.success('对话已清空')
  }

  return (
    <div className="h-screen flex flex-col bg-gradient-to-br from-blue-50 to-purple-50">
      {/* 顶部导航栏 */}
      <div className="glass-card m-4 p-4 flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <Avatar icon={<RobotOutlined />} className="bg-gradient-to-r from-blue-500 to-purple-600" size="large" />
          <div>
            <h1 className="text-xl font-bold text-gray-800">智能客服助手</h1>
            <p className="text-sm text-gray-500">基于 RAG + GraphRAG 技术</p>
          </div>
        </div>
        <Space size="middle">
          <Tooltip title="RAG 检索">
            <Tag color={useRAG ? 'blue' : 'default'} className="cursor-pointer" onClick={toggleRAG}>
              RAG {useRAG ? '已启用' : '已禁用'}
            </Tag>
          </Tooltip>
          <Tooltip title="GraphRAG 图谱增强">
            <Tag color={useGraphRAG ? 'purple' : 'default'} className="cursor-pointer" onClick={toggleGraphRAG}>
              GraphRAG {useGraphRAG ? '已启用' : '已禁用'}
            </Tag>
          </Tooltip>
          <Button icon={<SettingOutlined />} onClick={() => setSettingsVisible(true)}>
            设置
          </Button>
          <Button onClick={clearChat} danger>
            清空对话
          </Button>
        </Space>
      </div>

      {/* 消息列表 */}
      <div className="flex-1 overflow-y-auto px-4 pb-4">
        <div className="max-w-4xl mx-auto space-y-4">
          {messages.length === 0 && (
            <div className="text-center mt-20">
              <RobotOutlined className="text-8xl text-gray-300 mb-4" />
              <h2 className="text-2xl font-semibold text-gray-600 mb-2">欢迎来到智能客服系统</h2>
              <p className="text-gray-500 mb-6">我可以帮您解答各种问题，请随时提问</p>
              <div className="grid grid-cols-2 gap-4 max-w-2xl mx-auto">
                {[
                  '产品功能有哪些？',
                  '如何处理退款请求？',
                  '技术支持联系方式',
                  '会员权益说明'
                ].map((suggestion, index) => (
                  <Card
                    key={index}
                    hoverable
                    className="cursor-pointer transition-all hover:shadow-lg"
                    onClick={() => setInputValue(suggestion)}
                  >
                    <p className="text-gray-700">{suggestion}</p>
                  </Card>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={message.id}
              className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'} animate-slide-up`}
            >
              <div className={`flex max-w-[80%] ${message.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
                <Avatar
                  icon={message.role === 'user' ? <UserOutlined /> : <RobotOutlined />}
                  className={message.role === 'user' ? 'bg-blue-500 ml-3' : 'bg-purple-500 mr-3'}
                />
                <div>
                  <div
                    className={`${
                      message.role === 'user' ? 'chat-bubble-user' : 'chat-bubble-bot'
                    } px-4 py-3`}
                  >
                    {message.role === 'assistant' ? (
                      <div className="prose prose-sm max-w-none">
                        <ReactMarkdown>{message.content || '正在思考...'}</ReactMarkdown>
                      </div>
                    ) : (
                      <p className="text-white whitespace-pre-wrap">{message.content}</p>
                    )}
                  </div>
                  
                  {message.metadata && (message.metadata.rag_used || message.metadata.graphrag_used) && (
                    <div className="mt-2 flex items-center space-x-2 text-xs text-gray-500">
                      {message.metadata.rag_used && <Tag color="blue">RAG检索</Tag>}
                      {message.metadata.graphrag_used && <Tag color="purple">图谱增强</Tag>}
                      {message.metadata.confidence && (
                        <span>置信度: {(message.metadata.confidence * 100).toFixed(0)}%</span>
                      )}
                    </div>
                  )}
                  
                  <div className="text-xs text-gray-400 mt-1">
                    {dayjs(message.timestamp).format('HH:mm:ss')}
                  </div>
                </div>
              </div>
            </div>
          ))}

          {isLoading && (
            <div className="flex justify-start animate-slide-up">
              <div className="flex items-center space-x-3">
                <Avatar icon={<RobotOutlined />} className="bg-purple-500" />
                <div className="chat-bubble-bot px-4 py-3">
                  <div className="flex space-x-2">
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce animation-delay-200"></div>
                    <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce animation-delay-400"></div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {error && (
            <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded-lg">
              {error}
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* 输入框 */}
      <div className="glass-card m-4 p-4">
        <div className="max-w-4xl mx-auto flex items-end space-x-3">
          <Input.TextArea
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="输入您的问题... (Shift + Enter 换行)"
            autoSize={{ minRows: 1, maxRows: 6 }}
            className="flex-1"
            disabled={isLoading}
          />
          <Button
            type="primary"
            icon={<SendOutlined />}
            onClick={handleSend}
            loading={isLoading}
            size="large"
            disabled={!inputValue.trim()}
            className="btn-primary"
          >
            发送
          </Button>
        </div>
      </div>

      {/* 设置抽屉 */}
      <Drawer
        title="系统设置"
        placement="right"
        onClose={() => setSettingsVisible(false)}
        open={settingsVisible}
      >
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          <Card title="RAG 设置" size="small">
            <Space direction="vertical" style={{ width: '100%' }}>
              <div className="flex justify-between items-center">
                <span>启用向量检索</span>
                <Switch checked={useRAG} onChange={toggleRAG} />
              </div>
              <p className="text-sm text-gray-500">使用语义相似度检索相关文档</p>
            </Space>
          </Card>

          <Card title="GraphRAG 设置" size="small">
            <Space direction="vertical" style={{ width: '100%' }}>
              <div className="flex justify-between items-center">
                <span>启用知识图谱</span>
                <Switch checked={useGraphRAG} onChange={toggleGraphRAG} />
              </div>
              <p className="text-sm text-gray-500">利用实体关系增强回答准确性</p>
            </Space>
          </Card>
        </Space>
      </Drawer>
    </div>
  )
}

export default ChatPage