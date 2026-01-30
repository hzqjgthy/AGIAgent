import React, { useEffect } from 'react';
import { List, Card, Typography, Tag, Space, Empty, Tooltip } from 'antd';
import { MessageOutlined, ClockCircleOutlined, DeleteOutlined } from '@ant-design/icons';
import { useDispatch, useSelector } from 'react-redux';
import { getConversations, setCurrentConversation, deleteConversation } from '../services/slices/chatSlice';
import './ConversationList.css';

const { Text } = Typography;

const ConversationList = ({ collapsed }) => {
  const dispatch = useDispatch();
  const { conversations, currentConversation } = useSelector((state) => state.chat);

  useEffect(() => {
    dispatch(getConversations());
  }, [dispatch]);

  const handleSelect = (conversation) => {
    dispatch(setCurrentConversation(conversation.id));
  };

  const handleDelete = (e, conversationId) => {
    e.stopPropagation();
    dispatch(deleteConversation(conversationId));
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    
    if (diff < 60000) return '刚刚';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`;
    if (diff < 604800000) return `${Math.floor(diff / 86400000)}天前`;
    
    return date.toLocaleDateString('zh-CN');
  };

  if (collapsed) {
    return null;
  }

  return (
    <div className="conversation-list">
      <div className="conversation-list-header">
        <h3>对话历史</h3>
      </div>
      <div className="conversations-container">
        {conversations.length === 0 ? (
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="暂无对话记录"
            style={{ marginTop: '60px' }}
          />
        ) : (
          <List
            dataSource={conversations}
            renderItem={(conversation) => (
              <Card
                key={conversation.id}
                className={`conversation-card ${currentConversation === conversation.id ? 'active' : ''}`}
                onClick={() => handleSelect(conversation)}
                hoverable
                size="small"
              >
                <div className="conversation-header">
                  <Tooltip title={conversation.title}>
                    <Text strong ellipsis className="conversation-title">
                      {conversation.title}
                    </Text>
                  </Tooltip>
                  <Tooltip title="删除对话">
                    <DeleteOutlined
                      className="delete-icon"
                      onClick={(e) => handleDelete(e, conversation.id)}
                    />
                  </Tooltip>
                </div>
                <Space className="conversation-meta" size="small">
                  <Tag icon={<MessageOutlined />} color="blue" className="message-count">
                    {conversation.message_count} 条消息
                  </Tag>
                  <Tag icon={<ClockCircleOutlined />} color="default">
                    {formatDate(conversation.updated_at)}
                  </Tag>
                </Space>
              </Card>
            )}
          />
        )}
      </div>
    </div>
  );
};

export default ConversationList;