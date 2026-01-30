import React, { useState, useEffect, useRef } from 'react';
import { Input, Button, List, Tag, Space, message, Spin, Empty, Tooltip } from 'antd';
import { SendOutlined, PlusOutlined, MessageOutlined, StarOutlined, DeleteOutlined } from '@ant-design/icons';
import { chatAPI } from '../utils/api';
import ReactMarkdown from 'react-markdown';

interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
  confidence_score?: number;
  sources?: any;
}

interface Conversation {
  id: number;
  title: string;
  status: string;
  message_count: number;
  created_at: string;
  last_activity: string;
}

const ChatInterface: React.FC = () => {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversation, setCurrentConversation] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadConversations();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const loadConversations = async () => {
    setLoading(true);
    try {
      const response = await chatAPI.getConversations();
      setConversations(response.data.conversations);
    } catch (error: any) {
      message.error('加载对话列表失败');
    } finally {
      setLoading(false);
    }
  };

  const createNewConversation = async () => {
    try {
      const response = await chatAPI.createConversation();
      const newConv = response.data;
      setConversations([newConv, ...conversations]);
      setCurrentConversation(newConv.conversation_id);
      setMessages([]);
    } catch (error: any) {
      message.error('创建对话失败');
    }
  };

  const loadMessages = async (conversationId: number) => {
    setLoading(true);
    try {
      const response = await chatAPI.getMessages(conversationId);
      setMessages(response.data.messages);
      setCurrentConversation(conversationId);
    } catch (error: any) {
      message.error('加载消息失败');
    } finally {
      setLoading(false);
    }
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || !currentConversation) {
      if (!currentConversation) {
        message.warning('请先创建对话');
      }
      return;
    }

    const userMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: inputMessage,
      created_at: new Date().toISOString(),
    };

    setMessages([...messages, userMessage]);
    setInputMessage('');
    setSending(true);

    try {
      const response = await chatAPI.sendMessage(currentConversation, inputMessage, true);
      const assistantMessage: Message = {
        id: response.data.message_id,
        role: 'assistant',
        content: response.data.response,
        created_at: response.data.created_at,
        confidence_score: response.data.confidence_score,
        sources: response.data.sources,
      };
      setMessages(prev => [...prev, assistantMessage]);
    } catch (error: any) {
      message.error('发送消息失败');
    } finally {
      setSending(false);
    }
  };

  const deleteConversation = async (conversationId: number, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await chatAPI.deleteConversation(conversationId);
      setConversations(conversations.filter(c => c.id !== conversationId));
      if (currentConversation === conversationId) {
        setCurrentConversation(null);
        setMessages([]);
      }
      message.success('对话已删除');
    } catch (error: any) {
      message.error('删除失败');
    }
  };

  return (
    <div style={{ display: 'flex', height: 'calc(100vh - 64px)', background: '#f0f2f5' }}>
      {/* 侧边栏 */}
      <div style={{
        width: 280,
        background: '#fff',
        borderRight: '1px solid #e8e8e8',
        display: 'flex',
        flexDirection: 'column',
      }}>
        <div style={{ padding: '16px', borderBottom: '1px solid #e8e8e8' }}>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={createNewConversation}
            block
            size="large"
          >
            新建对话
          </Button>
        </div>
        
        <div style={{ flex: 1, overflow: 'auto', padding: '8px' }}>
          <Spin spinning={loading}>
            {conversations.length === 0 ? (
              <Empty description="暂无对话" style={{ marginTop: '40px' }} />
            ) : (
              conversations.map(conv => (
                <div
                  key={conv.id}
                  onClick={() => loadMessages(conv.id)}
                  style={{
                    padding: '12px',
                    marginBottom: '8px',
                    borderRadius: '8px',
                    cursor: 'pointer',
                    background: currentConversation === conv.id ? '#e6f7ff' : '#fff',
                    border: currentConversation === conv.id ? '1px solid #1890ff' : '1px solid #f0f0f0',
                    transition: 'all 0.3s',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div style={{ flex: 1, overflow: 'hidden' }}>
                      <div style={{
                        fontWeight: 'bold',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap',
                      }}>
                        <MessageOutlined style={{ marginRight: '8px' }} />
                        {conv.title}
                      </div>
                      <div style={{ fontSize: '12px', color: '#999', marginTop: '4px' }}>
                        {conv.message_count} 条消息
                      </div>
                    </div>
                    <Tooltip title="删除对话">
                      <DeleteOutlined
                        onClick={(e) => deleteConversation(conv.id, e)}
                        style={{ color: '#ff4d4f', cursor: 'pointer' }}
                      />
                    </Tooltip>
                  </div>
                </div>
              ))
            )}
          </Spin>
        </div>
      </div>

      {/* 聊天区域 */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', background: '#fff' }}>
        <div style={{
          flex: 1,
          overflow: 'auto',
          padding: '24px',
          background: '#fafafa',
        }}>
          {messages.length === 0 ? (
            <div style={{
              height: '100%',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              color: '#999',
            }}>
              <MessageOutlined style={{ fontSize: '64px', marginBottom: '16px' }} />
              <div style={{ fontSize: '18px' }}>开始新的对话</div>
            </div>
          ) : (
            <List
              dataSource={messages}
              renderItem={(msg) => (
                <div key={msg.id} style={{ marginBottom: '24px' }}>
                  <div style={{
                    display: 'flex',
                    justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
                  }}>
                    <div style={{
                      maxWidth: '70%',
                      padding: '12px 16px',
                      borderRadius: '12px',
                      background: msg.role === 'user' ? '#1890ff' : '#fff',
                      color: msg.role === 'user' ? '#fff' : '#333',
                      boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
                    }}>
                      {msg.role === 'assistant' ? (
                        <ReactMarkdown>{msg.content}</ReactMarkdown>
                      ) : (
                        msg.content
                      )}
                      
                      {msg.confidence_score && (
                        <div style={{ marginTop: '8px', fontSize: '12px', opacity: 0.7 }}>
                          置信度: {(msg.confidence_score * 100).toFixed(1)}%
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}
            />
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* 输入区域 */}
        <div style={{
          padding: '16px',
          borderTop: '1px solid #e8e8e8',
          background: '#fff',
        }}>
          <Space.Compact style={{ width: '100%' }}>
            <Input
              size="large"
              placeholder="输入消息... (Enter发送)"
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onPressEnter={sendMessage}
              disabled={sending || !currentConversation}
            />
            <Button
              type="primary"
              size="large"
              icon={<SendOutlined />}
              onClick={sendMessage}
              loading={sending}
              disabled={!currentConversation}
            >
              发送
            </Button>
          </Space.Compact>
          <div style={{ marginTop: '8px', fontSize: '12px', color: '#999' }}>
            <Tag color="blue">RAG启用</Tag>
            <Tag color="green">GraphRAG启用</Tag>
            {sending && <Tag color="processing">AI思考中...</Tag>}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;