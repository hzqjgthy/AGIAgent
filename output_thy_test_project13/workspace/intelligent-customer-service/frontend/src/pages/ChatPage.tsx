import { useState, useEffect, useRef } from 'react';
import {
  Card,
  Input,
  Button,
  Select,
  Space,
  message,
  Typography,
  Tag,
  Switch,
  Divider,
  List,
  Avatar,
  Empty,
  Spin,
} from 'antd';
import {
  SendOutlined,
  RobotOutlined,
  UserOutlined,
  ThunderboltOutlined,
  DatabaseOutlined,
  ArrowRightOutlined,
} from '@ant-design/icons';
import { conversationAPI, knowledgeAPI } from '../services/api';
import type { Message, KnowledgeBase } from '../types';

const { TextArea } = Input;
const { Option } = Select;
const { Text } = Typography;

const ChatPage = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string>();
  const [selectedKB, setSelectedKB] = useState<string>();
  const [knowledgeBases, setKnowledgeBases] = useState<KnowledgeBase[]>([]);
  const [useRAG, setUseRAG] = useState(true);
  const [useGraph, setUseGraph] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetchKnowledgeBases();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const fetchKnowledgeBases = async () => {
    try {
      const response = await knowledgeAPI.list({ page: 1, page_size: 100 });
      setKnowledgeBases(response.data.items || []);
      if (response.data.items?.length > 0) {
        setSelectedKB(response.data.items[0].id);
      }
    } catch (error) {
      console.error('Failed to fetch knowledge bases:', error);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSend = async () => {
    if (!inputValue.trim()) {
      message.warning('请输入消息');
      return;
    }

    if (!selectedKB) {
      message.warning('请先选择知识库');
      return;
    }

    const userMessage: Message = {
      role: 'user',
      content: inputValue,
      created_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue('');
    setLoading(true);

    try {
      const response = await conversationAPI.chat({
        message: inputValue,
        kb_id: selectedKB,
        conversation_id: conversationId,
        use_rag: useRAG,
        use_graph: useGraph,
      });

      const assistantMessage: Message = {
        role: 'assistant',
        content: response.data.answer,
        created_at: new Date().toISOString(),
      };

      setMessages((prev) => [...prev, assistantMessage]);
      setConversationId(response.data.conversation_id);
    } catch (error: any) {
      message.error(error.response?.data?.detail || '发送消息失败');
      setMessages((prev) => prev.slice(0, -1));
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleNewChat = () => {
    setMessages([]);
    setConversationId(undefined);
  };

  return (
    <div className="h-full flex flex-col space-y-4">
      {/* 顶部工具栏 */}
      <Card size="small" className="shadow-sm">
        <div className="flex justify-between items-center">
          <Space size="large">
            <div>
              <Text type="secondary" className="text-sm">
                知识库：
              </Text>
              <Select
                style={{ width: 200 }}
                value={selectedKB}
                onChange={setSelectedKB}
                placeholder="选择知识库"
              >
                {knowledgeBases.map((kb) => (
                  <Option key={kb.id} value={kb.id}>
                    <DatabaseOutlined className="mr-2" />
                    {kb.name}
                  </Option>
                ))}
              </Select>
            </div>

            <Divider type="vertical" />

            <Space>
              <Text type="secondary">RAG检索：</Text>
              <Switch
                checked={useRAG}
                onChange={setUseRAG}
                checkedChildren="开启"
                unCheckedChildren="关闭"
              />
              <Tag color="blue">向量搜索</Tag>
            </Space>

            <Space>
              <Text type="secondary">图谱增强：</Text>
              <Switch
                checked={useGraph}
                onChange={setUseGraph}
                checkedChildren="开启"
                unCheckedChildren="关闭"
              />
              <Tag color="purple">知识推理</Tag>
            </Space>
          </Space>

          <Button onClick={handleNewChat}>新建对话</Button>
        </div>
      </Card>

      {/* 消息列表 */}
      <Card
        className="flex-1 overflow-hidden"
        bodyStyle={{ height: '100%', display: 'flex', flexDirection: 'column' }}
      >
        <div className="flex-1 overflow-y-auto px-4">
          {messages.length === 0 ? (
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description={
                <div className="text-center">
                  <p className="text-gray-500 mb-4">开始您的智能对话</p>
                  <div className="text-left bg-blue-50 p-4 rounded-lg max-w-md mx-auto">
                    <p className="font-medium mb-2">💡 提示：</p>
                    <ul className="text-sm text-gray-600 space-y-1">
                      <li>• 选择相关知识库以获得更准确的回答</li>
                      <li>• 开启 RAG 检索以利用文档内容</li>
                      <li>• 开启图谱增强以获得深度推理能力</li>
                    </ul>
                  </div>
                </div>
              }
            />
          ) : (
            <List
              dataSource={messages}
              renderItem={(msg) => (
                <div
                  className={`flex mb-4 ${
                    msg.role === 'user' ? 'justify-end' : 'justify-start'
                  }`}
                >
                  {msg.role === 'assistant' && (
                    <Avatar
                      icon={<RobotOutlined />}
                      style={{ backgroundColor: '#1890ff', marginRight: 12 }}
                    />
                  )}
                  <div
                    className={`max-w-2xl p-4 rounded-lg ${
                      msg.role === 'user'
                        ? 'bg-blue-500 text-white'
                        : 'bg-gray-100 text-gray-800'
                    }`}
                  >
                    <div className="font-medium mb-1">
                      {msg.role === 'user' ? '您' : 'AI助手'}
                    </div>
                    <div className="whitespace-pre-wrap">{msg.content}</div>
                    <div
                      className={`text-xs mt-2 ${
                        msg.role === 'user' ? 'text-blue-100' : 'text-gray-400'
                      }`}
                    >
                      {new Date(msg.created_at).toLocaleTimeString()}
                    </div>
                  </div>
                  {msg.role === 'user' && (
                    <Avatar
                      icon={<UserOutlined />}
                      style={{ backgroundColor: '#52c41a', marginLeft: 12 }}
                    />
                  )}
                </div>
              )}
            />
          )}
          {loading && (
            <div className="flex justify-start mb-4">
              <Avatar
                icon={<RobotOutlined />}
                style={{ backgroundColor: '#1890ff', marginRight: 12 }}
              />
              <div className="bg-gray-100 p-4 rounded-lg">
                <Spin size="small" />
                <span className="ml-2 text-gray-500">AI 正在思考...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* 输入框 */}
        <div className="border-t pt-4 mt-4">
          <div className="flex space-x-2">
            <TextArea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="输入您的问题... (Enter发送，Shift+Enter换行)"
              autoSize={{ minRows: 1, maxRows: 6 }}
              disabled={loading}
              className="flex-1"
            />
            <Button
              type="primary"
              icon={<SendOutlined />}
              onClick={handleSend}
              loading={loading}
              size="large"
              className="h-auto"
            >
              发送
            </Button>
          </div>
          <div className="flex justify-between mt-2 text-xs text-gray-400">
            <Space>
              <span>Enter: 发送</span>
              <span>Shift + Enter: 换行</span>
            </Space>
            <Space>
              <ThunderboltOutlined />
              <span>由 RAG + GraphRAG 驱动</span>
            </Space>
          </div>
        </div>
      </Card>
    </div>
  );
};

export default ChatPage;