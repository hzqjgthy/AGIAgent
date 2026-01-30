import React, { useState, useEffect, useRef } from 'react';
import { 
  Layout, Input, Button, Card, List, Tag, Space, 
  Dropdown, Modal, Switch, message, Drawer, Spin, Empty 
} from 'antd';
import { 
  SendOutlined, PlusOutlined, UserOutlined, RobotOutlined, 
  HistoryOutlined, SettingOutlined, DatabaseOutlined, 
  LogoutOutlined, DeleteOutlined, ThunderboltOutlined 
} from '@ant-design/icons';
import { useNavigate } from 'react-router-dom';
import { chatAPI, knowledgeAPI, authAPI } from '../services/api';
import './Chat.css';

const { Sider, Content } = Layout;
const { TextArea } = Input;

const Chat = () => {
  const navigate = useNavigate();
  const messagesEndRef = useRef(null);
  
  // 状态管理
  const [conversations, setConversations] = useState([]);
  const [currentConversation, setCurrentConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [loading, setLoading] = useState(false);
  const [user, setUser] = useState(null);
  const [knowledgeBases, setKnowledgeBases] = useState([]);
  const [selectedKBs, setSelectedKBs] = useState([]);
  
  // 设置
  const [useRAG, setUseRAG] = useState(true);
  const [useGraph, setUseGraph] = useState(true);
  const [settingsVisible, setSettingsVisible] = useState(false);
  
  // 初始化
  useEffect(() => {
    const userData = JSON.parse(localStorage.getItem('user') || 'null');
    if (!userData) {
      navigate('/login');
      return;
    }
    setUser(userData);
    loadConversations();
    loadKnowledgeBases();
  }, [navigate]);
  
  // 自动滚动到底部
  useEffect(() => {
    scrollToBottom();
  }, [messages]);
  
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };
  
  // 加载对话列表
  const loadConversations = async () => {
    try {
      const response = await chatAPI.getConversations({ page: 1, page_size: 50 });
      setConversations(response.items || []);
      
      // 如果有对话，加载第一个
      if (response.items && response.items.length > 0) {
        loadConversation(response.items[0].id);
      } else {
        // 创建新对话
        createNewConversation();
      }
    } catch (error) {
      console.error('加载对话失败:', error);
    }
  };
  
  // 加载知识库列表
  const loadKnowledgeBases = async () => {
    try {
      const response = await knowledgeAPI.getKnowledgeBases({ is_active: true });
      setKnowledgeBases(response.items || []);
      
      // 默认选择所有知识库
      const kbIds = (response.items || []).map(kb => kb.id);
      setSelectedKBs(kbIds);
    } catch (error) {
      console.error('加载知识库失败:', error);
    }
  };
  
  // 加载对话详情和消息
  const loadConversation = async (conversationId) => {
    try {
      const [convResponse, msgResponse] = await Promise.all([
        chatAPI.getConversation(conversationId),
        chatAPI.getMessages(conversationId, { page: 1, page_size: 100 })
      ]);
      
      setCurrentConversation(convResponse);
      setMessages(msgResponse.items || []);
    } catch (error) {
      console.error('加载对话详情失败:', error);
    }
  };
  
  // 创建新对话
  const createNewConversation = async () => {
    try {
      const response = await chatAPI.createConversation({});
      setCurrentConversation(response);
      setMessages([]);
      loadConversations(); // 刷新对话列表
    } catch (error) {
      console.error('创建对话失败:', error);
      message.error('创建对话失败');
    }
  };
  
  // 删除对话
  const deleteConversation = async (conversationId, event) => {
    event.stopPropagation();
    
    Modal.confirm({
      title: '确认删除',
      content: '确定要删除这个对话吗？此操作不可恢复。',
      okText: '删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        try {
          await chatAPI.deleteConversation(conversationId);
          message.success('对话已删除');
          loadConversations();
        } catch (error) {
          console.error('删除对话失败:', error);
        }
      },
    });
  };
  
  // 发送消息
  const sendMessage = async () => {
    if (!inputValue.trim() || loading) return;
    
    const query = inputValue.trim();
    setInputValue('');
    setLoading(true);
    
    // 添加用户消息到界面
    const userMsg = {
      role: 'user',
      content: query,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, userMsg]);
    
    try {
      const response = await chatAPI.sendMessage({
        query: query,
        conversation_id: currentConversation?.id,
        use_rag: useRAG,
        use_graph: useGraph,
        knowledge_base_ids: selectedKBs.length > 0 ? selectedKBs : undefined,
      });
      
      // 添加助手回复到界面
      const assistantMsg = {
        role: 'assistant',
        content: response.answer,
        metadata: {
          sources: response.sources,
          graph_context: response.graph_context,
          response_time: response.metadata?.response_time,
        },
        created_at: new Date().toISOString(),
      };
      setMessages(prev => [...prev, assistantMsg]);
      
      // 更新对话标题
      if (messages.length === 0 && query.length <= 50) {
        setCurrentConversation(prev => ({
          ...prev,
          title: query,
        }));
      }
    } catch (error) {
      console.error('发送消息失败:', error);
      message.error('发送失败，请重试');
      // 移除用户消息
      setMessages(prev => prev.slice(0, -1));
    } finally {
      setLoading(false);
    }
  };
  
  // 登出
  const handleLogout = () => {
    Modal.confirm({
      title: '确认退出',
      content: '确定要退出登录吗？',
      okText: '退出',
      cancelText: '取消',
      onOk: () => {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        navigate('/login');
      },
    });
  };
  
  // 渲染消息项
  const renderMessage = (msg) => {
    const isUser = msg.role === 'user';
    const sources = msg.metadata?.sources || [];
    const graphContext = msg.metadata?.graph_context;
    
    return (
      <div key={msg.id || `${msg.role}-${msg.created_at}`} className={`message-item ${isUser ? 'user' : 'assistant'}`}>
        <div className="message-avatar">
          {isUser ? <UserOutlined /> : <RobotOutlined />}
        </div>
        <div className="message-content-wrapper">
          <div className="message-header">
            <span className="message-role">
              {isUser ? '我' : 'AI助手'}
            </span>
            {msg.metadata?.response_time && (
              <span className="message-time">
                {msg.metadata.response_time}ms
              </span>
            )}
          </div>
          <div className="message-bubble">
            <div className="message-text">{msg.content}</div>
            
            {/* 来源引用 */}
            {sources.length > 0 && (
              <div className="message-sources">
                <div className="sources-title">
                  <DatabaseOutlined /> 参考来源
                </div>
                <div className="sources-list">
                  {sources.slice(0, 3).map((source, idx) => (
                    <Tag key={idx} color="blue">
                      {source.metadata?.title || `文档 ${idx + 1}`}
                      {source.score && ` (${(source.score * 100).toFixed(0)}%)`}
                    </Tag>
                  ))}
                </div>
              </div>
            )}
            
            {/* 图谱上下文 */}
            {graphContext && (
              <div className="message-graph">
                <div className="graph-title">
                  <ThunderboltOutlined /> 知识图谱推理
                </div>
                <div className="graph-context">
                  {graphContext.path && (
                    <Tag color="purple">路径: {graphContext.path}</Tag>
                  )}
                  {graphContext.entities && (
                    <Tag color="cyan">实体: {graphContext.entities}</Tag>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    );
  };
  
  // 侧边栏菜单项
  const menuItems = [
    {
      key: 'new',
      icon: <PlusOutlined />,
      label: '新建对话',
      onClick: createNewConversation,
    },
    {
      type: 'divider',
    },
    {
      key: 'settings',
      icon: <SettingOutlined />,
      label: '设置',
      onClick: () => setSettingsVisible(true),
    },
    {
      type: 'divider',
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: '退出登录',
      onClick: handleLogout,
    },
  ];
  
  return (
    <Layout className="chat-layout">
      {/* 侧边栏 */}
      <Sider width={280} className="chat-sider">
        <div className="sider-header">
          <div className="user-info">
            <UserOutlined />
            <span>{user?.full_name || user?.username}</span>
          </div>
        </div>
        
        <div className="sider-menu">
          <Button
            type="primary"
            icon={<PlusOutlined />}
            block
            onClick={createNewConversation}
            className="new-chat-btn"
          >
            新建对话
          </Button>
          
          <div className="conversation-list">
            <div className="list-title">
              <HistoryOutlined />
              <span>历史对话</span>
            </div>
            <List
              dataSource={conversations}
              renderItem={(conv) => (
                <List.Item
                  key={conv.id}
                  className={`conversation-item ${currentConversation?.id === conv.id ? 'active' : ''}`}
                  onClick={() => loadConversation(conv.id)}
                  actions={[
                    <Button
                      type="text"
                      icon={<DeleteOutlined />}
                      size="small"
                      danger
                      onClick={(e) => deleteConversation(conv.id, e)}
                    />
                  ]}
                >
                  <div className="conversation-title">
                    {conv.title || '新对话'}
                  </div>
                  <div className="conversation-meta">
                    {conv.message_count || 0} 条消息
                  </div>
                </List.Item>
              )}
            />
          </div>
        </div>
      </Sider>
      
      {/* 主内容区 */}
      <Content className="chat-content">
        <div className="chat-header">
          <div className="header-title">
            <RobotOutlined />
            <span>{currentConversation?.title || '智能客服助手'}</span>
          </div>
          <Space>
            <Button
              type="text"
              icon={<SettingOutlined />}
              onClick={() => setSettingsVisible(true)}
            >
              设置
            </Button>
          </Space>
        </div>
        
        {/* 消息列表 */}
        <div className="messages-container">
          {messages.length === 0 ? (
            <div className="empty-state">
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description={
                  <div>
                    <p>你好！我是智能客服助手</p>
                    <p className="empty-hint">我可以基于知识库和知识图谱为您提供准确的回答</p>
                  </div>
                }
              />
            </div>
          ) : (
            <div className="messages-list">
              {messages.map(renderMessage)}
              {loading && (
                <div className="message-item assistant">
                  <div className="message-avatar">
                    <RobotOutlined />
                  </div>
                  <div className="message-content-wrapper">
                    <div className="message-bubble">
                      <Spin size="small" /> 正在思考...
                    </div>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>
        
        {/* 输入区域 */}
        <div className="input-container">
          <div className="input-wrapper">
            <TextArea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onPressEnter={(e) => {
                if (!e.shiftKey) {
                  e.preventDefault();
                  sendMessage();
                }
              }}
              placeholder="输入您的问题... (Enter发送，Shift+Enter换行)"
              autoSize={{ minRows: 1, maxRows: 6 }}
              disabled={loading}
              className="message-input"
            />
            <Button
              type="primary"
              icon={<SendOutlined />}
              onClick={sendMessage}
              loading={loading}
              disabled={!inputValue.trim()}
              className="send-button"
            >
              发送
            </Button>
          </div>
          <div className="input-footer">
            <Space size="middle">
              <span className="footer-tag">
                <Tag color={useRAG ? 'blue' : 'default'}>
                  RAG {useRAG ? '已启用' : '已禁用'}
                </Tag>
              </span>
              <span className="footer-tag">
                <Tag color={useGraph ? 'purple' : 'default'}>
                  GraphRAG {useGraph ? '已启用' : '已禁用'}
                </Tag>
              </span>
              <span className="footer-info">
                {selectedKBs.length > 0 ? `${selectedKBs.length} 个知识库` : '未选择知识库'}
              </span>
            </Space>
          </div>
        </div>
      </Content>
      
      {/* 设置抽屉 */}
      <Drawer
        title="对话设置"
        placement="right"
        onClose={() => setSettingsVisible(false)}
        visible={settingsVisible}
        width={350}
      >
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          <div>
            <div className="setting-item-title">检索配置</div>
            <div className="setting-item">
              <span>RAG检索</span>
              <Switch checked={useRAG} onChange={setUseRAG} />
            </div>
            <div className="setting-desc">
              启用向量数据库检索相关文档片段
            </div>
          </div>
          
          <div>
            <div className="setting-item-title">图谱配置</div>
            <div className="setting-item">
              <span>GraphRAG</span>
              <Switch checked={useGraph} onChange={setUseGraph} />
            </div>
            <div className="setting-desc">
              启用知识图谱进行实体关系推理
            </div>
          </div>
          
          <div>
            <div className="setting-item-title">知识库选择</div>
            <div className="kb-selection">
              {knowledgeBases.map(kb => (
                <div key={kb.id} className="kb-item">
                  <span>{kb.name}</span>
                  <Switch
                    checked={selectedKBs.includes(kb.id)}
                    onChange={(checked) => {
                      if (checked) {
                        setSelectedKBs([...selectedKBs, kb.id]);
                      } else {
                        setSelectedKBs(selectedKBs.filter(id => id !== kb.id));
                      }
                    }}
                  />
                </div>
              ))}
            </div>
          </div>
        </Space>
      </Drawer>
    </Layout>
  );
};

export default Chat;