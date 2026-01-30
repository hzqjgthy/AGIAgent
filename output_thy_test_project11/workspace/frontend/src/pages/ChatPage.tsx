import React, { useState, useEffect, useRef } from 'react';
import { Send, Loader2, Plus, Trash2 } from 'lucide-react';
import { useChatStore } from '../store/chatStore';
import { useSendMessage, useGetConversations, useGetMessages } from '../services/chatService';

const ChatPage: React.FC = () => {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { 
    currentConversation, 
    setCurrentConversation,
    conversations,
    setConversations,
    addMessage 
  } = useChatStore();

  const { data: convs } = useGetConversations();
  const { data: messages } = useGetMessages(currentConversation?.id);
  const sendMessage = useSendMessage();

  useEffect(() => {
    if (convs) {
      setConversations(convs);
    }
  }, [convs, setConversations]);

  useEffect(() => {
    if (messages) {
      // 更新消息到store
    }
  }, [messages]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSendMessage = async () => {
    if (!input.trim()) return;

    const userMessage = input;
    setInput('');

    // 立即添加用户消息到UI
    addMessage({
      role: 'user',
      content: userMessage,
      created_at: new Date(),
    });

    try {
      const response = await sendMessage.mutateAsync({
        content: userMessage,
        conversation_id: currentConversation?.id,
        use_hybrid_search: true,
      });

      // 添加AI回复
      addMessage({
        role: 'assistant',
        content: response.content,
        created_at: new Date(response.created_at),
      });

      if (!currentConversation && response.conversation_id) {
        setCurrentConversation({
          id: response.conversation_id,
          title: userMessage.substring(0, 50) + '...',
        });
      }
    } catch (error) {
      console.error('发送消息失败:', error);
      addMessage({
        role: 'assistant',
        content: '抱歉，发送消息时出现错误，请稍后重试。',
        created_at: new Date(),
      });
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const createNewConversation = () => {
    setCurrentConversation(null);
  };

  return (
    <div className="flex h-screen bg-gray-50">
      {/* 侧边栏 */}
      <div className="w-80 bg-white border-r border-gray-200 flex flex-col">
        <div className="p-4 border-b border-gray-200">
          <button
            onClick={createNewConversation}
            className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            <Plus size={20} />
            新建对话
          </button>
        </div>
        
        <div className="flex-1 overflow-y-auto p-2">
          <h3 className="text-sm font-semibold text-gray-500 px-2 py-2">历史对话</h3>
          {conversations.map((conv) => (
            <button
              key={conv.id}
              onClick={() => setCurrentConversation(conv)}
              className={`w-full text-left px-3 py-2 rounded-lg mb-1 transition-colors ${
                currentConversation?.id === conv.id
                  ? 'bg-blue-50 text-blue-700'
                  : 'hover:bg-gray-100'
              }`}
            >
              <div className="font-medium truncate">{conv.title}</div>
              <div className="text-xs text-gray-400 mt-1">
                {new Date(conv.updated_at).toLocaleDateString()}
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* 主聊天区域 */}
      <div className="flex-1 flex flex-col">
        <div className="bg-white border-b border-gray-200 px-6 py-4">
          <h1 className="text-xl font-semibold text-gray-800">智能客服助手</h1>
          <p className="text-sm text-gray-500 mt-1">
            基于RAG和知识图谱的智能问答系统
          </p>
        </div>

        {/* 消息列表 */}
        <div className="flex-1 overflow-y-auto p-6">
          <div className="max-w-4xl mx-auto space-y-4">
            {!messages || messages.length === 0 ? (
              <div className="text-center py-20">
                <div className="text-6xl mb-4">🤖</div>
                <h2 className="text-2xl font-semibold text-gray-700 mb-2">
                  欢迎使用智能客服系统
                </h2>
                <p className="text-gray-500 mb-6">
                  我可以帮您解答问题、提供信息和建议
                </p>
                <div className="grid grid-cols-2 gap-4 max-w-2xl mx-auto">
                  {[
                    '产品功能介绍',
                    '使用帮助',
                    '常见问题',
                    '技术支持',
                  ].map((topic) => (
                    <button
                      key={topic}
                      onClick={() => setInput(topic)}
                      className="p-4 bg-white border border-gray-200 rounded-lg hover:border-blue-300 hover:shadow-md transition-all text-left"
                    >
                      <div className="font-medium text-gray-700">{topic}</div>
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((message, index) => (
                <div
                  key={index}
                  className={`flex ${
                    message.role === 'user' ? 'justify-end' : 'justify-start'
                  }`}
                >
                  <div
                    className={`max-w-[80%] rounded-2xl px-4 py-3 ${
                      message.role === 'user'
                        ? 'bg-blue-600 text-white'
                        : 'bg-white border border-gray-200 text-gray-800'
                    }`}
                  >
                    <div className="whitespace-pre-wrap">{message.content}</div>
                    {message.metadata?.retrieved_docs && (
                      <div className="mt-2 text-xs opacity-70">
                        参考文档: {message.metadata.retrieved_docs.length} 条
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}
            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* 输入框 */}
        <div className="bg-white border-t border-gray-200 p-4">
          <div className="max-w-4xl mx-auto">
            <div className="flex items-end gap-3">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="输入您的问题..."
                rows={1}
                className="flex-1 border border-gray-300 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
                style={{ minHeight: '48px', maxHeight: '200px' }}
              />
              <button
                onClick={handleSendMessage}
                disabled={!input.trim() || sendMessage.isPending}
                className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
              >
                {sendMessage.isPending ? (
                  <Loader2 size={20} className="animate-spin" />
                ) : (
                  <Send size={20} />
                )}
                发送
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatPage;