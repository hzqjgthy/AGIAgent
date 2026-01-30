import { useState, useEffect, useRef } from 'react'
import { 
  Layout, 
  Input, 
  Button, 
  List, 
  Card, 
  Tag, 
  Space, 
  Typography, 
  Spin,
  Empty,
  Select,
  Switch,
  Collapse,
  message
} from 'antd'
import { SendOutlined, FileTextOutlined, PlusOutlined } from '@ant-design/icons'
import { chatService } from '@/services/chatService'
import type { Message, Conversation, ChatResponse } from '@/types'
import ReactMarkdown from 'react-markdown'

const { Sider, Content } = Layout
const { TextArea } = Input
const { Title, Text, Paragraph } = Typography
const { Panel } = Collapse

const ChatPage = () => {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [loadingConversations, setLoadingConversations] = useState(false)
  const [useRAG, setUseRAG] = useState(true)
  const [useGraph, setUseGraph] = useState(true)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    loadConversations()
  }, [])

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  const loadConversations = async () => {
    try {
      setLoadingConversations(true)
      const data = await chatService.getConversations({ limit: 50 })
      setConversations(data.items || [])
      
      if (data.items && data.items.length > 0) {
        loadConversation(data.items[0].id)
      }
    } catch (error) {
      console.error('加载对话列表失败:', error)
    } finally {
      setLoadingConversations(false)
    }
  }

  const loadConversation = async (conversationId: string) => {
    try {
      const data = await chatService.getMessages(conversationId)
      setMessages(data.items || [])
      
      const conversation = conversations.find(c => c.id === conversationId)
      setCurrentConversation(conversation || null)
    } catch (error) {
      console.error('加载对话失败:', error)
    }
  }

  const handleSendMessage = async () => {
    if (!input.trim()) {
      message.warning('请输入消息')
      return
    }

    const userMessage: Message = {
      id: Date.now().toString(),
      conversation_id: currentConversation?.id || '',
      role: 'user',
      content: input,
      created_at: new Date().toISOString()
    }

    setMessages(prev => [...prev, userMessage])
    setInput('')
    setLoading(true)

    try {
      const response: ChatResponse = await chatService.sendMessage({
        message: input,
        conversation_id: currentConversation?.id,
        use_rag: useRAG,
        use_graph: useGraph
      })

      const assistantMessage: Message = {
        id: response.message_id,
        conversation_id: response.conversation_id,
        role: 'assistant',
        content: response.answer,
        retrieved_documents: JSON.stringify(response.sources),
        graph_entities: JSON.stringify(response.graph_entities),
        created_at: new Date().toISOString()
      }

      setMessages(prev => [...prev, assistantMessage])

      if (!currentConversation) {
        loadConversations()
      }
    } catch (error) {
      message.error('发送消息失败')
      console.error(error)
    } finally {
      setLoading(false)
    }
  }

  const handleNewConversation = async () => {
    try {
      const data = await chatService.createConversation('新对话')
      setConversations(prev => [data, ...prev])
      setCurrentConversation(data)
      setMessages([])
    } catch (error) {
      message.error('创建对话失败')
      console.error(error)
    }
  }

  const handleDeleteConversation = async (conversationId: string) => {
    try {
      await chatService.deleteConversation(conversationId)
      setConversations(prev => prev.filter(c => c.id !== conversationId))
      if (currentConversation?.id === conversationId) {
        setCurrentConversation(null)
        setMessages([])
      }
      message.success('删除成功')
    } catch (error) {
      message.error('删除失败')
      console.error(error)
    }
  }

  const renderMessage = (msg: Message) => {
    const isUser = msg.role === 'user'
    const sources = msg.retrieved_documents ? JSON.parse(msg.retrieved_documents) : []
    const graphEntities = msg.graph_entities ? JSON.parse(msg.graph_entities) : []

    return (
      <div
        key={msg.id}
        style={{
          display: 'flex',
          justifyContent: isUser ? 'flex-end' : 'flex-start',
          marginBottom: 16
        }}
      >
        <Card
          style={{
            maxWidth: '70%',
            background: isUser ? '#1890ff' : '#f5f5f5',
            color: isUser ? '#fff' : '#000'
          }}
        >
          <div style={{ marginBottom: 8 }}>
            <ReactMarkdown>{msg.content}</ReactMarkdown>
          </div>
          
          {!isUser && sources.length > 0 && (
            <Collapse ghost size="small" style={{ marginTop: 12 }}>
              <Panel header={`参考文档 (${sources.length})`} key="sources">
                <Space direction="vertical" style={{ width: '100%' }}>
                  {sources.map((source: any, index: number) => (
                    <Card key={index} size="small">
                      <Paragraph ellipsis={{ rows: 2 }}>
                        {source.content}
                      </Paragraph>
                      {source.metadata && (
                        <Text type="secondary" style={{ fontSize: 12 }}>
                          来源: {source.metadata.source || '未知'}
                        </Text>
                      )}
                    </Card>
                  ))}
                </Space>
              </Panel>
            </Collapse>
          )}

          {!isUser && graphEntities.length > 0 && (
            <Collapse ghost size="small" style={{ marginTop: 8 }}>
              <Panel header={`图谱实体 (${graphEntities.length})`} key="entities">
                <Space wrap>
                  {graphEntities.map((entity: any, index: number) => (
                    <Tag key={index} color="blue">
                      {entity.name} ({entity.type})
                    </Tag>
                  ))}
                </Space>
              </Panel>
            </Collapse>
          )}

          <div style={{ 
            marginTop: 8, 
            fontSize: 12, 
            opacity: 0.7,
            textAlign: 'right'
          }}>
            {new Date(msg.created_at).toLocaleString()}
          </div>
        </Card>
      </div>
    )
  }

  return (
    <Layout style={{ height: 'calc(100vh - 112px)' }}>
      <Sider 
        width={280} 
        style={{ 
          background: '#fff',
          borderRight: '1px solid #f0f0f0',
          overflowY: 'auto'
        }}
      >
        <div style={{ padding: 16 }}>
          <Button 
            type="primary" 
            icon={<PlusOutlined />} 
            onClick={handleNewConversation}
            block
          >
            新建对话
          </Button>
        </div>
        
        <List
          loading={loadingConversations}
          dataSource={conversations}
          renderItem={(item) => (
            <List.Item
              style={{
                padding: '12px 16px',
                cursor: 'pointer',
                background: currentConversation?.id === item.id ? '#e6f7ff' : 'transparent'
              }}
              onClick={() => loadConversation(item.id)}
            >
              <List.Item.Meta
                avatar={<FileTextOutlined />}
                title={
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <Text ellipsis style={{ maxWidth: 180 }}>
                      {item.title}
                    </Text>
                    <Button 
                      type="link" 
                      danger 
                      size="small"
                      onClick={(e) => {
                        e.stopPropagation()
                        handleDeleteConversation(item.id)
                      }}
                    >
                      删除
                    </Button>
                  </div>
                }
                description={new Date(item.updated_at).toLocaleDateString()}
              />
            </List.Item>
          )}
        />
      </Sider>

      <Layout>
        <Content style={{ display: 'flex', flexDirection: 'column' }}>
          <div style={{ 
            padding: '16px 24px',
            borderBottom: '1px solid #f0f0f0',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center'
          }}>
            <Title level={4} style={{ margin: 0 }}>
              {currentConversation?.title || '智能对话'}
            </Title>
            <Space>
              <Text>RAG:</Text>
              <Switch checked={useRAG} onChange={setUseRAG} />
              <Text style={{ marginLeft: 8 }}>GraphRAG:</Text>
              <Switch checked={useGraph} onChange={setUseGraph} />
            </Space>
          </div>

          <div style={{ 
            flex: 1, 
            overflowY: 'auto', 
            padding: 24,
            background: '#fafafa'
          }}>
            {messages.length === 0 ? (
              <Empty 
                description="开始对话" 
                style={{ marginTop: 100 }}
              />
            ) : (
              <>
                {messages.map(renderMessage)}
                {loading && (
                  <div style={{ textAlign: 'center', padding: 20 }}>
                    <Spin />
                  </div>
                )}
              </>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div style={{ 
            padding: 16, 
            borderTop: '1px solid #f0f0f0',
            background: '#fff'
          }}>
            <Space.Compact style={{ width: '100%' }}>
              <TextArea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onPressEnter={(e) => {
                  if (!e.shiftKey) {
                    e.preventDefault()
                    handleSendMessage()
                  }
                }}
                placeholder="输入消息... (Shift+Enter 换行)"
                autoSize={{ minRows: 1, maxRows: 4 }}
                disabled={loading}
              />
              <Button
                type="primary"
                icon={<SendOutlined />}
                onClick={handleSendMessage}
                loading={loading}
                disabled={!input.trim()}
              >
                发送
              </Button>
            </Space.Compact>
          </div>
        </Content>
      </Layout>
    </Layout>
  )
}

export default ChatPage