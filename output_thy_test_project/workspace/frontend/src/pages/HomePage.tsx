import React, { useState, useEffect } from 'react';
import { Layout, Row, Col, Card, Tabs, Button, List, Typography, message, Popconfirm } from 'antd';
import { PlusOutlined, DeleteOutlined, MessageOutlined } from '@ant-design/icons';
import ChatBox from '../components/ChatBox';
import { chatAPI } from '../services/api';

const { Header, Content, Sider } = Layout;
const { Title } = Typography;

interface Conversation {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

const HomePage: React.FC = () => {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<number>();
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadConversations();
  }, []);

  const loadConversations = async () => {
    try {
      const data = await chatAPI.getConversations();
      setConversations(data.conversations || []);
    } catch (error) {
      message.error('加载对话列表失败');
    }
  };

  const handleNewChat = () => {
    setCurrentConversationId(undefined);
  };

  const handleSelectConversation = (id: number) => {
    setCurrentConversationId(id);
  };

  const handleDeleteConversation = async (id: number) => {
    try {
      await chatAPI.deleteConversation(id);
      message.success('删除成功');
      loadConversations();
      if (currentConversationId === id) {
        setCurrentConversationId(undefined);
      }
    } catch (error) {
      message.error('删除失败');
    }
  };

  const handleConversationChange = (id: number) => {
    loadConversations();
  };

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header className="bg-white shadow-sm px-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center">
            <MessageOutlined className="text-2xl text-blue-500 mr-3" />
            <Title level={3} className="!mb-0">智能客服系统</Title>
          </div>
          <Button type="primary" icon={<PlusOutlined />} onClick={handleNewChat}>
            新建对话
          </Button>
        </div>
      </Header>
      
      <Layout>
        <Sider width={300} className="bg-white border-r">
          <div className="p-4">
            <Title level={5} className="mb-4">对话历史</Title>
            <List
              dataSource={conversations}
              renderItem={(item) => (
                <List.Item
                  key={item.id}
                  className={`cursor-pointer rounded mb-2 p-2 ${
                    currentConversationId === item.id ? 'bg-blue-50' : 'hover:bg-gray-50'
                  }`}
                  onClick={() => handleSelectConversation(item.id)}
                  actions={[
                    <Popconfirm
                      title="确定删除这个对话吗？"
                      onConfirm={(e) => {
                        e?.stopPropagation();
                        handleDeleteConversation(item.id);
                      }}
                      okText="确定"
                      cancelText="取消"
                    >
                      <DeleteOutlined 
                        className="text-red-500 hover:text-red-600"
                        onClick={(e) => e.stopPropagation()}
                      />
                    </Popconfirm>
                  ]}
                >
                  <List.Item.Meta
                    title={<div className="truncate">{item.title}</div>}
                    description={new Date(item.updated_at).toLocaleDateString()}
                  />
                </List.Item>
              )}
            />
          </div>
        </Sider>
        
        <Content style={{ padding: '24px' }}>
          <Card className="h-full" bodyStyle={{ height: 'calc(100vh - 180px)', padding: 0 }}>
            <ChatBox 
              conversationId={currentConversationId}
              onConversationChange={handleConversationChange}
            />
          </Card>
        </Content>
      </Layout>
    </Layout>
  );
};

export default HomePage;