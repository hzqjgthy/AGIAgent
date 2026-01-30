import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { chatAPI } from '../api';

export const sendMessage = createAsyncThunk(
  'chat/sendMessage',
  async ({ message, conversationId, useRag = true, ragType = 'hybrid' }, { rejectWithValue }) => {
    try {
      const response = await chatAPI.sendMessage({
        message,
        conversation_id: conversationId,
        use_rag: useRag,
        rag_type: ragType,
      });
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '发送消息失败');
    }
  }
);

export const getConversations = createAsyncThunk(
  'chat/getConversations',
  async (params = {}, { rejectWithValue }) => {
    try {
      const response = await chatAPI.getConversations(params);
      return response;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '获取会话列表失败');
    }
  }
);

export const getMessages = createAsyncThunk(
  'chat/getMessages',
  async (conversationId, { rejectWithValue }) => {
    try {
      const response = await chatAPI.getMessages(conversationId);
      return { conversationId, messages: response };
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '获取消息失败');
    }
  }
);

export const deleteConversation = createAsyncThunk(
  'chat/deleteConversation',
  async (conversationId, { rejectWithValue }) => {
    try {
      await chatAPI.deleteConversation(conversationId);
      return conversationId;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '删除会话失败');
    }
  }
);

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    conversations: [],
    currentConversation: null,
    messages: [],
    loading: false,
    sending: false,
    error: null,
  },
  reducers: {
    setCurrentConversation: (state, action) => {
      state.currentConversation = action.payload;
      state.messages = [];
    },
    addMessage: (state, action) => {
      state.messages.push(action.payload);
    },
    clearMessages: (state) => {
      state.messages = [];
    },
    clearError: (state) => {
      state.error = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => {
        state.sending = true;
        state.error = null;
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.sending = false;
        // 添加用户消息
        state.messages.push({
          id: Date.now(),
          role: 'user',
          content: action.meta.arg.message,
          created_at: new Date().toISOString(),
        });
        // 添加助手回复
        state.messages.push({
          id: action.payload.message_id,
          role: 'assistant',
          content: action.payload.message,
          created_at: new Date().toISOString(),
          sources: action.payload.sources,
          rag_type: action.payload.rag_type,
          confidence_score: action.payload.confidence_score,
        });
        // 更新当前会话ID
        state.currentConversation = action.payload.conversation_id;
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.sending = false;
        state.error = action.payload;
      })
      .addCase(getConversations.pending, (state) => {
        state.loading = true;
      })
      .addCase(getConversations.fulfilled, (state, action) => {
        state.loading = false;
        state.conversations = action.payload;
      })
      .addCase(getConversations.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      .addCase(getMessages.fulfilled, (state, action) => {
        state.messages = action.payload.messages;
      })
      .addCase(deleteConversation.fulfilled, (state, action) => {
        state.conversations = state.conversations.filter(
          (conv) => conv.id !== action.payload
        );
        if (state.currentConversation === action.payload) {
          state.currentConversation = null;
          state.messages = [];
        }
      });
  },
});

export const { setCurrentConversation, addMessage, clearMessages, clearError } = chatSlice.actions;
export default chatSlice.reducer;