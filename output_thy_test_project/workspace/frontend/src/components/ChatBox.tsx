import React, { useState, useRef, useEffect } from 'react';
import { Input, Button, Card, Space, Switch, Tag, message, Spin } from 'antd';
import { SendOutlined, RobotOutlined, UserOutlined } from '@ant-design/icons';
import { chatAPI } from '../services/api';
import { marked } from 'marked';
import DOMPurify from 'dompurify';

interface Message {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  sources?: any[];
  created_at: string;
}

interface ChatBoxProps {
  conversationId?: number;
  onConversationChange?: (id: number) => void;
}

const ChatBox: React.FC<ChatBoxProps> = ({ conversationId, onConversationChange }) => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [useRag, setUseRag] = useState(true);
  const [useGraph, setUseGraph] = useState(true);
  const [currentConversationId, setCurrentConversationId] = useState<number | undefined>(conversationId);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (currentConversationId) {
      loadMessages(currentConversationId);
    }
  }, [currentConversationId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const loadMessages = async (convId: number) => {
    try {
      const data = await chatAPI.getMessages(convId);
      setMessages(data.messages || []);
    } catch (error) {
      message.error('加载消息失败');
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSend = async () => {
    if (!input.trim()) return;

    const userMessage = input.trim();
    setInput('');
    setLoading(true);

    // 添加用户消息到界面
    const tempUserMessage: Message = {
      id: Date.now(),
      role: 'user',
      content: userMessage,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, tempUserMessage]);

    try {
      const response = await chatAPI.sendMessage(
        userMessage,
        currentConversationId,
        useRag,
        useGraph
      );

      // 添加助手回复
      const assistantMessage: Message = {
        id: response.message_id,
        role: 'assistant',
        content: response.answer,
        sources: response.sources,
        created_at: new Date().toISOString(),
      };

      setMessages(prev => [...prev, assistantMessage]);

      // 更新会话ID
      if (response.conversation_id !== currentConversationId) {
        setCurrentConversationId(response.conversation_id);
        onConversationChange?.(response.conversation_id);
      }
    } catch (error) {
      message.error('发送消息失败');
      // 移除临时用户消息
      setMessages(prev => prev.slice(0, -1));
    } finally {
      setLoading(false);
    }
  };

  const renderMessage = (msg: Message) => {
    const isUser = msg.role === 'user';
    const markdownContent = DOMPurify.sanitize(marked(msg.content) as string);

    return (
      <div key={msg.id} className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-4`}>
        <div className={`flex max-w-[80%] ${isUser ? 'flex-row-reverse' : 'flex-row'}`}>
          <div className={`flex-shrink-0 ${isUser ? 'ml-2' : 'mr-2'}`}>
            {isUser ? (
              <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center">
                <UserOutlined className="text-white" />
              </div>
            ) : (
              <div className="w-8 h-8 rounded-full bg-green-500 flex items-center justify-center">
                <RobotOutlined className="text-white" />
              </div>
            )}
          </div>
          <div className={`${isUser ? 'bg-blue-500 text-white' : 'bg-white border border-gray-200'} rounded-lg p-3 shadow-sm`}>
            <div 
              className="prose prose-sm max-w-none"
              dangerouslySetInnerHTML={{ __html: markdownContent }}
            />
            {msg.sources && msg.sources.length > 0 && (
              <div className="mt-2 pt-2 border-t border-gray-200">
                <Tag color="green">来源</Tag>
                <div className="text-xs mt-1">
                  {msg.sources.map((source, idx) => (
                    <div key={idx} className="truncate">
                      • {source.content.substring(0, 100)}...
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="flex flex-col h-full bg-gray-50">
      {/* 控制面板 */}
      <Card size="small" className="mb-2">
        <Space>
          <span>使用RAG:</span>
          <Switch checked={useRag} onChange={setUseRag} />
          <span>使用图谱:</span>
          <Switch checked={useGraph} onChange={setUseGraph} />
        </Space>
      </Card>

      {/* 消息区域 */}
      <div className="flex-1 overflow-y-auto p-4">
        {messages.length === 0 ? (
          <div className="flex items-center justify-center h-full text-gray-400">
            <div className="text-center">
              <RobotOutlined className="text-6xl mb-4" />
              <p>开始对话吧！</p>
            </div>
          </div>
        ) : (
          messages.map(renderMessage)
        )}
        {loading && (
          <div className="flex justify-start mb-4">
            <div className="flex">
              <div className="w-8 h-8 rounded-full bg-green-500 flex items-center justify-center mr-2">
                <RobotOutlined className="text-white" />
              </div>
              <div className="bg-white border border-gray-200 rounded-lg p-3 shadow-sm">
                <Spin size="small" />
              </div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* 输入区域 */}
      <div className="p-4 bg-white border-t">
        <Space.Compact style={{ width: '100%' }}>
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onPressEnter={handleSend}
            placeholder="输入您的问题..."
            disabled={loading}
            size="large"
          />
          <Button
            type="primary"
            icon={<SendOutlined />}
            onClick={handleSend}
            loading={loading}
            size="large"
          >
            发送
          </Button>
        </Space.Compact>
      </div>
    </div>
  );
};

export default ChatBox;