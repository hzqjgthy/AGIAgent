import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import api from '../utils/api';

// 异步操作：上传文档
export const uploadDocument = createAsyncThunk(
  'documents/uploadDocument',
  async (file, { rejectWithValue }) => {
    try {
      const formData = new FormData();
      formData.append('file', file);
      
      const response = await api.post('/api/v1/documents/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        onUploadProgress: (progressEvent) => {
          const progress = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total
          );
          // 可以在这里dispatch一个action来更新进度
        },
      });
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '上传失败');
    }
  }
);

// 异步操作：获取文档列表
export const getDocuments = createAsyncThunk(
  'documents/getDocuments',
  async (_, { rejectWithValue }) => {
    try {
      const response = await api.get('/api/v1/documents');
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '获取文档列表失败');
    }
  }
);

// 异步操作：删除文档
export const deleteDocument = createAsyncThunk(
  'documents/deleteDocument',
  async (documentId, { rejectWithValue }) => {
    try {
      await api.delete(`/api/v1/documents/${documentId}`);
      return documentId;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '删除文档失败');
    }
  }
);

// 异步操作：重新索引文档
export const reindexDocument = createAsyncThunk(
  'documents/reindexDocument',
  async (documentId, { rejectWithValue }) => {
    try {
      const response = await api.post(`/api/v1/documents/${documentId}/reindex`);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.response?.data?.detail || '重新索引失败');
    }
  }
);

const documentsSlice = createSlice({
  name: 'documents',
  initialState: {
    documents: [],
    uploading: false,
    uploadProgress: 0,
    loading: false,
    deleting: false,
    reindexing: false,
    error: null,
  },
  reducers: {
    clearError: (state) => {
      state.error = null;
    },
    setUploadProgress: (state, action) => {
      state.uploadProgress = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      // uploadDocument
      .addCase(uploadDocument.pending, (state) => {
        state.uploading = true;
        state.uploadProgress = 0;
        state.error = null;
      })
      .addCase(uploadDocument.fulfilled, (state, action) => {
        state.uploading = false;
        state.uploadProgress = 100;
        state.documents.unshift(action.payload);
      })
      .addCase(uploadDocument.rejected, (state, action) => {
        state.uploading = false;
        state.uploadProgress = 0;
        state.error = action.payload;
      })
      // getDocuments
      .addCase(getDocuments.pending, (state) => {
        state.loading = true;
      })
      .addCase(getDocuments.fulfilled, (state, action) => {
        state.loading = false;
        state.documents = action.payload;
      })
      .addCase(getDocuments.rejected, (state, action) => {
        state.loading = false;
        state.error = action.payload;
      })
      // deleteDocument
      .addCase(deleteDocument.pending, (state) => {
        state.deleting = true;
      })
      .addCase(deleteDocument.fulfilled, (state, action) => {
        state.deleting = false;
        state.documents = state.documents.filter(
          (doc) => doc.id !== action.payload
        );
      })
      .addCase(deleteDocument.rejected, (state, action) => {
        state.deleting = false;
        state.error = action.payload;
      })
      // reindexDocument
      .addCase(reindexDocument.pending, (state) => {
        state.reindexing = true;
      })
      .addCase(reindexDocument.fulfilled, (state, action) => {
        state.reindexing = false;
        const index = state.documents.findIndex(
          (doc) => doc.id === action.payload.id
        );
        if (index !== -1) {
          state.documents[index] = action.payload;
        }
      })
      .addCase(reindexDocument.rejected, (state, action) => {
        state.reindexing = false;
        state.error = action.payload;
      });
  },
});

export const { clearError, setUploadProgress } = documentsSlice.actions;
export default documentsSlice.reducer;