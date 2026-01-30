import React, { useState, useEffect, useRef } from 'react';
import { Input, Button, Card, Tag, Space, Tooltip, Spin, Empty, Select, Switch } from 'antd';
import { SendOutlined, RobotOutlined, UserOutlined, FileTextOutlined, BulbOutlined } from '@ant-design/icons';
import { useDispatch, useSelector } from 'react-redux';
import { sendMessage, setCurrentConversation } from '../services/slices/chatSlice';
import './ChatInterface.css';

const { TextArea } = Input;
const { Option } = Select;

const ChatInterface = () => {
  const dispatch = useDispatch();
  const { messages, sending, currentConversation } = useSelector((state) => state.chat);
  const [inputValue, setInputValue] = useState('');
  const [useRag, setUseRag] = useState(true);
  const [ragType, setRagType] = useState('hybrid');
  const messagesEndRef = useRef(null);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSend = async () => {
    if (!inputValue.trim() || sending) return;

    const message = inputValue.trim();
    setInputValue('');

    dispatch(
      sendMessage({
        message,
        conversationId: currentConversation,
        useRag,
        ragType,
      })
    );
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const renderMessage = (msg) => {
    const isUser = msg.role === 'user';
    const hasSources = msg.sources && msg.sources.length > 0;

    return (
      <div key={msg.id} className={`message ${isUser ? 'user-message' : 'assistant-message'}`}>
        <div className="message-avatar">
          {isUser ? <UserOutlined /> : <RobotOutlined />}
        </div>
        <div className="message-content">
          <div className="message-text">{msg.content}</div>
          {!isUser && hasSources && (
            <div className="message-sources">
              <Tag icon={<FileTextOutlined />} color="blue">
                引用来源 ({msg.sources.length})
              </Tag>
              <div className="sources-list">
                {msg.sources.map((source, idx) => (
                  <Tooltip key={idx} title={source.content}>
                    <Tag className="source-tag">
                      <BulbOutlined />
                      相关度: {(source.score * 100).toFixed(0)}%
                      {source.metadata?.filename && ` - ${source.metadata.filename}`}
                    </Tag>
                  </Tooltip>
                ))}
              </div>
            </div>
          )}
          {!isUser && msg.confidence_score !== undefined && (
            <div className="confidence-score">
              <Tag color={msg.confidence_score > 70 ? 'green' : 'orange'}>
                置信度: {msg.confidence_score}%
              </Tag>
              <Tag>{msg.rag_type === 'hybrid' ? '混合检索' : msg.rag_type === 'vector' ? '向量检索' : '图谱检索'}</Tag>
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="chat-interface">
      <div className="chat-header">
        <h2>智能客服助手</h2>
        <Space>
          <span>RAG功能:</span>
          <Switch checked={useRag} onChange={setUseRag} checkedChildren="开" unCheckedChildren="关" />
          <Select value={ragType} onChange={setRagType} style={{ width: 120 }} disabled={!useRag}>
            <Option value="hybrid">混合检索</Option>
            <Option value="vector">向量检索</Option>
            <Option value="graph">图谱检索</Option>
          </Select>
        </Space>
      </div>

      <div className="messages-container">
        {messages.length === 0 ? (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="开始对话吧！问我任何问题。"
            style={{ marginTop: '100px' }}
          />
        ) : (
          messages.map(renderMessage)
        )}
        {sending && (
          <div className="message assistant-message">
            <div className="message-avatar">
              <RobotOutlined />
            </div>
            <div className="message-content">
              <Spin size="small" /> 正在思考...
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="input-container">
        <TextArea
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="输入您的问题... (按Enter发送，Shift+Enter换行)"
          autoSize={{ minRows: 2, maxRows: 6 }}
          disabled={sending}
        />
        <Button
          type="primary"
          icon={<SendOutlined />}
          onClick={handleSend}
          loading={sending}
          disabled={!inputValue.trim()}
          className="send-button"
        >
          发送
        </Button>
      </div>
    </div>
  );
};

export default ChatInterface;