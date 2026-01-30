// 用户类型
export interface User {
  id: number;
  username: string;
  email: string;
  full_name?: string;
  is_active: boolean;
  is_superuser: boolean;
  created_at: string;
}

// 消息角色
export type MessageRole = 'user' | 'assistant' | 'system';

// 消息类型
export interface Message {
  id: number;
  conversation_id?: number;
  user_id?: number;
  role: MessageRole;
  content: string;
  sources?: Source[];
  similarity_score?: number;
  created_at: string;
}

// 来源类型
export interface Source {
  content: string;
  metadata: {
    document_id: number;
    chunk_index: number;
    page_number?: number;
    source?: string;
  };
  score: number;
}

// 对话类型
export interface Conversation {
  id: number;
  user_id: number;
  title: string;
  status: 'active' | 'archived' | 'closed';
  session_id?: string;
  message_count?: number;
  created_at: string;
  updated_at: string;
}

// 文档状态
export type DocumentStatus = 'pending' | 'processing' | 'completed' | 'failed';

// 文档类型
export interface Document {
  id: number;
  uploader_id: number;
  filename: string;
  file_path: string;
  file_size: number;
  status: DocumentStatus;
  chunk_count?: number;
  processing_details?: {
    rag_enabled: boolean;
    graphrag_enabled: boolean;
    entity_count?: number;
    relation_count?: number;
    chunk_ids?: string[];
  };
  error_message?: string;
  created_at: string;
  updated_at: string;
}

// 页面Props类型
export interface LoginProps {
  onLogin: (user: User, token: string) => void;
}

export interface ChatPageProps {
  user: User;
  onLogout: () => void;
}

export interface DocumentsPageProps {
  user: User;
  onLogout: () => void;
}

export interface DashboardPageProps {
  user: User;
  onLogout: () => void;
}

// API响应类型
export interface APIResponse<T> {
  data: T;
  message?: string;
  error?: string;
}

// 聊天请求类型
export interface ChatRequest {
  message: string;
  conversation_id?: number;
  use_rag?: boolean;
  use_graphrag?: boolean;
}

// 聊天响应类型
export interface ChatResponse {
  conversation_id: number;
  message_id: number;
  role: MessageRole;
  content: string;
  sources?: Source[];
  tokens_used: number;
  created_at: string;
}

// 文档上传响应类型
export interface DocumentUploadResponse {
  id: number;
  filename: string;
  status: DocumentStatus;
  chunk_count?: number;
  message: string;
}

// Token类型
export interface Token {
  access_token: string;
  token_type: string;
  user: User;
}

// 统计数据类型
export interface Stats {
  totalDocuments: number;
  totalConversations: number;
  totalMessages: number;
  processingDocuments: number;
}