import React, { useState, useEffect, useRef } from 'react';
import {
  Layout,
  Input,
  Button,
  List,
  Avatar,
  Switch,
  Space,
  message,
  Drawer,
  Tag,
  Spin,
  Empty
} from 'antd';
import {
  SendOutlined,
  RobotOutlined,
  UserOutlined,
  FileTextOutlined,
  LogoutOutlined,
  MenuOutlined,
  PlusOutlined,
  DeleteOutlined
} from '@ant-design/icons';
import { chatAPI } from '../services/api';
import type { ChatPageProps, Message, Conversation } from '../types';

const { Sider, Content } = Layout;
const { TextArea } = Input;

const ChatPage: React.FC<ChatPageProps> = ({ user, onLogout }) => {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [useRAG, setUseRAG] = useState(true);
  const [useGraphRAG, setUseGraphRAG] = useState(true);
  const [sidebarVisible, setSidebarVisible] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // 加载对话列表
  useEffect(() => {
    loadConversations();
  }, []);

  // 自动滚动到底部
  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadConversations = async () => {
    setLoading(true);
    try {
      const response = await chatAPI.getConversations({ limit: 50 });
      setConversations(response.data);
      
      // 如果有对话，自动加载最新的
      if (response.data.length > 0 && !currentConversation) {
        await loadConversation(response.data[0].id);
      }
    } catch (error: any) {
      console.error('加载对话列表失败:', error);
      message.error('加载对话列表失败');
    } finally {
      setLoading(false);
    }
  };

  const loadConversation = async (conversationId: number) => {
    setLoading(true);
    try {
      const [convRes, msgRes] = await Promise.all([
        chatAPI.getConversation(conversationId),
        chatAPI.getMessages(conversationId, { limit: 100 })
      ]);
      
      setCurrentConversation(convRes.data);
      setMessages(msgRes.data);
    } catch (error: any) {
      console.error('加载对话失败:', error);
      message.error('加载对话失败');
    } finally {
      setLoading(false);
    }
  };

  const createNewConversation = () => {
    setCurrentConversation(null);
    setMessages([]);
    setInputValue('');
  };

  const sendMessage = async () => {
    if (!inputValue.trim()) {
      message.warning('请输入消息');
      return;
    }

    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: inputValue,
      created_at: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputValue('');
    setSending(true);

    try {
      const response = await chatAPI.sendMessage({
        message: inputValue,
        conversation_id: currentConversation?.id,
        use_rag: useRAG,
        use_graphrag: useGraphRAG
      });

      const assistantMessage: Message = {
        id: response.data.message_id,
        role: 'assistant',
        content: response.data.content,
        sources: response.data.sources || [],
        created_at: response.data.created_at
      };

      setMessages(prev => [...prev, assistantMessage]);
      
      // 更新对话列表
      if (response.data.conversation_id !== currentConversation?.id) {
        await loadConversations();
        await loadConversation(response.data.conversation_id);
      }
    } catch (error: any) {
      console.error('发送消息失败:', error);
      message.error(error.response?.data?.detail || '发送消息失败');
      
      // 移除失败的用户消息
      setMessages(prev => prev.filter(m => m.id !== userMessage.id));
    } finally {
      setSending(false);
    }
  };

  const deleteConversation = async (conversationId: number) => {
    try {
      await chatAPI.deleteConversation(conversationId);
      message.success('删除成功');
      
      if (currentConversation?.id === conversationId) {
        setCurrentConversation(null);
        setMessages([]);
      }
      
      await loadConversations();
    } catch (error: any) {
      console.error('删除对话失败:', error);
      message.error('删除对话失败');
    }
  };

  return (
    <div className="chat-container">
      {/* 侧边栏 */}
      <Sider
        width={300}
        style={{ 
          background: '#fff', 
          borderRadius: 8,
          overflow: 'auto',
          marginRight: 24
        }}
        breakpoint="lg"
        collapsedWidth={0}
        collapsible
        collapsed={!sidebarVisible}
        onCollapse={(collapsed) => setSidebarVisible(!collapsed)}
      >
        <div style={{ padding: 16 }}>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={createNewConversation}
            block
            style={{ marginBottom: 16 }}
          >
            新建对话
          </Button>

          <List
            loading={loading}
            dataSource={conversations}
            renderItem={(item) => (
              <List.Item
                style={{
                  padding: 12,
                  borderRadius: 8,
                  cursor: 'pointer',
                  background: currentConversation?.id === item.id ? '#e6f7ff' : 'transparent',
                  marginBottom: 8,
                  border: currentConversation?.id === item.id ? '1px solid #1890ff' : '1px solid transparent'
                }}
                onClick={() => loadConversation(item.id)}
              >
                <List.Item.Meta
                  avatar={<FileTextOutlined />}
                  title={
                    <div style={{ 
                      fontSize: 14, 
                      fontWeight: 500,
                      overflow: 'hidden',
                      textOverflow: 'ellipsis',
                      whiteSpace: 'nowrap'
                    }}>
                      {item.title}
                    </div>
                  }
                  description={
                    <div style={{ fontSize: 12, color: '#8c8c8c' }}>
                      {new Date(item.updated_at).toLocaleDateString()}
                    </div>
                  }
                />
                <Button
                  type="text"
                  danger
                  size="small"
                  icon={<DeleteOutlined />}
                  onClick={(e) => {
                    e.stopPropagation();
                    deleteConversation(item.id);
                  }}
                />
              </List.Item>
            )}
          />
        </div>
      </Sider>

      {/* 主聊天区域 */}
      <Content style={{ 
        background: '#fff', 
        borderRadius: 8,
        display: 'flex',
        flexDirection: 'column',
        overflow: 'hidden'
      }}>
        {/* 顶部栏 */}
        <div style={{
          padding: '16px 24px',
          borderBottom: '1px solid #f0f0f0',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center'
        }}>
          <Space>
            {!sidebarVisible && (
              <Button
                type="text"
                icon={<MenuOutlined />}
                onClick={() => setSidebarVisible(true)}
              />
            )}
            <div>
              <h3 style={{ margin: 0, fontSize: 18 }}>
                {currentConversation?.title || '新对话'}
              </h3>
              <p style={{ margin: 0, fontSize: 12, color: '#8c8c8c' }}>
                智能客服助手 · 在线
              </p>
            </div>
          </Space>

          <Space>
            <span style={{ fontSize: 12 }}>RAG检索</span>
            <Switch
              checked={useRAG}
              onChange={setUseRAG}
              checkedChildren="开"
              unCheckedChildren="关"
              size="small"
            />
            <span style={{ fontSize: 12 }}>图谱</span>
            <Switch
              checked={useGraphRAG}
              onChange={setUseGraphRAG}
              checkedChildren="开"
              unCheckedChildren="关"
              size="small"
            />
            <Button
              type="text"
              danger
              icon={<LogoutOutlined />}
              onClick={onLogout}
            >
              退出
            </Button>
          </Space>
        </div>

        {/* 消息列表 */}
        <div style={{
          flex: 1,
          padding: 24,
          overflowY: 'auto',
          background: '#fafafa'
        }}>
          {messages.length === 0 ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="开始您的对话吧"
              style={{ marginTop: 100 }}
            />
          ) : (
            <List
              dataSource={messages}
              renderItem={(msg) => (
                <div style={{
                  display: 'flex',
                  justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
                  marginBottom: 16
                }}>
                  <div style={{
                    maxWidth: '70%',
                    display: 'flex',
                    gap: 12,
                    flexDirection: msg.role === 'user' ? 'row-reverse' : 'row'
                  }}>
                    <Avatar
                      icon={msg.role === 'user' ? <UserOutlined /> : <RobotOutlined />}
                      style={{
                        background: msg.role === 'user' ? '#52c41a' : '#1890ff'
                      }}
                    />
                    <div>
                      <div style={{
                        padding: '12px 16px',
                        borderRadius: 12,
                        background: msg.role === 'user' ? '#1890ff' : '#fff',
                        color: msg.role === 'user' ? '#fff' : '#262626',
                        boxShadow: '0 1px 2px rgba(0,0,0,0.1)',
                        whiteSpace: 'pre-wrap',
                        wordBreak: 'break-word'
                      }}>
                        {msg.content}
                      </div>
                      
                      {msg.sources && msg.sources.length > 0 && (
                        <div style={{ marginTop: 8 }}>
                          <Tag color="blue">引用来源: {msg.sources.length}</Tag>
                        </div>
                      )}
                      
                      <div style={{
                        fontSize: 12,
                        color: '#8c8c8c',
                        marginTop: 4,
                        textAlign: msg.role === 'user' ? 'right' : 'left'
                      }}>
                        {new Date(msg.created_at).toLocaleTimeString()}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            />
          )}
          
          {sending && (
            <div style={{ display: 'flex', gap: 12, marginBottom: 16 }}>
              <Avatar icon={<RobotOutlined />} style={{ background: '#1890ff' }} />
              <div style={{ padding: '12px 16px', borderRadius: 12, background: '#fff' }}>
                <Spin size="small" />
              </div>
            </div>
          )}
          
          <div ref={messagesEndRef} />
        </div>

        {/* 输入区域 */}
        <div style={{
          padding: 16,
          borderTop: '1px solid #f0f0f0',
          background: '#fff'
        }}>
          <Input
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onPressEnter={sendMessage}
            placeholder="输入您的问题... (Enter发送)"
            disabled={sending}
            size="large"
            suffix={
              <Button
                type="primary"
                icon={<SendOutlined />}
                onClick={sendMessage}
                loading={sending}
              >
                发送
              </Button>
            }
          />
        </div>
      </Content>
    </div>
  );
};

export default ChatPage;