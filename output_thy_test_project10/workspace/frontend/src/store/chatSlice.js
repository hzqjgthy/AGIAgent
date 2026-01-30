import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../utils/api';

// 异步操作：发送消息
export const sendMessage = createAsyncThunk(
  'chat/sendMessage',
  async ({ message, conversationId, useRag, ragType }, { rejectWithValue }) => {
    try {
      const response = await api.post('/api/v1/chat/chat', {
        message,
        conversation_id: conversationId,
        use_rag: useRag,
        rag_type: ragType,
      });
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '发送消息失败');
    }
  }
);

// 异步操作：获取会话列表
export const getConversations = createAsyncThunk(
  'chat/getConversations',
  async (_, { rejectWithValue }) => {
    try {
      const response = await api.get('/api/v1/chat/conversations');
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '获取会话列表失败');
    }
  }
);

// 异步操作：获取会话消息
export const getMessages = createAsyncThunk(
  'chat/getMessages',
  async (conversationId, { rejectWithValue }) => {
    try {
      const response = await api.get(`/api/v1/chat/conversations/${conversationId}/messages`);
      return { conversationId, messages: response.data };
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '获取消息失败');
    }
  }
);

// 异步操作：删除会话
export const deleteConversation = createAsyncThunk(
  'chat/deleteConversation',
  async (conversationId, { rejectWithValue }) => {
    try {
      await api.delete(`/api/v1/chat/conversations/${conversationId}`);
      return conversationId;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '删除会话失败');
    }
  }
);

// 异步操作：创建新会话
export const createConversation = createAsyncThunk(
  'chat/createConversation',
  async (title, { rejectWithValue }) => {
    try {
      const response = await api.post('/api/v1/chat/conversations', null, {
        params: { title },
      });
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '创建会话失败');
    }
  }
);

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    messages: [],
    conversations: [],
    currentConversation: null,
    sending: false,
    loadingConversations: false,
    loadingMessages: false,
    error: null,
  },
  reducers: {
    setCurrentConversation: (state, action) => {
      state.currentConversation = action.payload;
    },
    clearMessages: (state) => {
      state.messages = [];
    },
    addMessage: (state, action) => {
      state.messages.push(action.payload);
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      // sendMessage
      .addCase(sendMessage.pending, (state) => {
        state.sending = true;
        state.error = null;
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.sending = false;
        // 添加用户消息和AI回复
        state.messages.push({
          id: action.payload.message_id - 1,
          role: 'user',
          content: action.payload.user_message,
        });
        state.messages.push({
          id: action.payload.message_id,
          role: 'assistant',
          content: action.payload.answer,
          sources: action.payload.sources,
          confidence_score: action.payload.confidence_score,
          rag_type: action.payload.rag_type,
        });
        // 更新当前会话ID
        state.currentConversation = action.payload.conversation_id;
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.sending = false;
        state.error = action.payload;
      })
      // getConversations
      .addCase(getConversations.pending, (state) => {
        state.loadingConversations = true;
      })
      .addCase(getConversations.fulfilled, (state, action) => {
        state.loadingConversations = false;
        state.conversations = action.payload;
      })
      .addCase(getConversations.rejected, (state, action) => {
        state.loadingConversations = false;
        state.error = action.payload;
      })
      // getMessages
      .addCase(getMessages.pending, (state) => {
        state.loadingMessages = true;
      })
      .addCase(getMessages.fulfilled, (state, action) => {
        state.loadingMessages = false;
        state.messages = action.payload.messages;
        state.currentConversation = action.payload.conversationId;
      })
      .addCase(getMessages.rejected, (state, action) => {
        state.loadingMessages = false;
        state.error = action.payload;
      })
      // deleteConversation
      .addCase(deleteConversation.fulfilled, (state, action) => {
        state.conversations = state.conversations.filter(
          (conv) => conv.id !== action.payload
        );
        if (state.currentConversation === action.payload) {
          state.currentConversation = null;
          state.messages = [];
        }
      })
      // createConversation
      .addCase(createConversation.fulfilled, (state, action) => {
        state.conversations.unshift(action.payload);
        state.currentConversation = action.payload.id;
        state.messages = [];
      });
  },
});

export const { setCurrentConversation, clearMessages, addMessage, clearError } = chatSlice.actions;
export default chatSlice.reducer;