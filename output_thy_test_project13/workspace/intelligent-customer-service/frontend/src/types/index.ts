// 用户相关类型
export interface User {
  id: string;
  username: string;
  email: string;
  role: 'admin' | 'agent' | 'user';
  is_active: boolean;
  created_at: string;
}

// 知识库相关类型
export interface KnowledgeBase {
  id: string;
  name: string;
  description: string;
  category: string;
  owner_id: string;
  document_count: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// 文档相关类型
export interface Document {
  id: string;
  kb_id: string;
  title: string;
  content: string;
  file_type: string;
  file_size: number;
  chunk_count: number;
  upload_status: 'pending' | 'processing' | 'completed' | 'failed';
  created_at: string;
}

// 对话相关类型
export interface Conversation {
  id: string;
  user_id: string;
  kb_id?: string;
  title: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant';
  content: string;
  created_at: string;
}

// 工单相关类型
export interface Ticket {
  id: string;
  title: string;
  description: string;
  status: 'open' | 'assigned' | 'in_progress' | 'closed';
  priority: 'low' | 'medium' | 'high' | 'urgent';
  user_id: string;
  assigned_to?: string;
  created_at: string;
  updated_at: string;
}

// RAG查询相关类型
export interface RAGQueryRequest {
  query: string;
  kb_id?: string;
  top_k?: number;
  use_graph?: boolean;
}

export interface RAGQueryResponse {
  answer: string;
  sources: Array<{
    content: string;
    score: number;
    metadata?: any;
  }>;
  confidence: number;
}

// 分析数据类型
export interface DashboardStats {
  total_conversations: number;
  total_tickets: number;
  avg_response_time: number;
  user_satisfaction: number;
  conversation_trend: Array<{ date: string; count: number }>;
  ticket_status_distribution: Array<{ status: string; count: number }>;
}
