// 用户相关类型
export interface User {
  id: string
  username: string
  email: string
  full_name: string
  is_active: boolean
  created_at: string
}

export interface LoginRequest {
  username: string
  password: string
}

export interface RegisterRequest {
  username: string
  email: string
  password: string
  full_name: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

// 对话相关类型
export interface Conversation {
  id: string
  user_id: string
  title: string
  message_count: number
  created_at: string
  updated_at: string
}

export interface Message {
  id: string
  conversation_id: string
  role: 'user' | 'assistant'
  content: string
  retrieved_documents?: string
  graph_entities?: string
  created_at: string
}

export interface ChatRequest {
  message: string
  conversation_id?: string
  use_rag?: boolean
  use_graph?: boolean
}

export interface ChatResponse {
  answer: string
  conversation_id: string
  message_id: string
  sources?: Array<{
    content: string
    metadata?: Record<string, any>
  }>
  graph_entities?: Array<{
    name: string
    type: string
    properties?: Record<string, any>
  }>
}

// 文档相关类型
export interface Document {
  id: string
  filename: string
  file_size: number
  file_type: string
  status: 'processing' | 'completed' | 'failed'
  chunk_count?: number
  created_at: string
  updated_at: string
}

export interface DocumentUploadResponse {
  id: string
  filename: string
  status: string
}

// 知识图谱相关类型
export interface GraphEntity {
  id: string
  name: string
  type: string
  properties?: Record<string, any>
  created_at: string
}

export interface GraphStats {
  total_nodes: number
  total_relationships: number
  node_types: Record<string, number>
  relationship_types: Record<string, number>
}

export interface GraphVisualizationData {
  nodes: Array<{
    id: string
    label: string
    type: string
    properties?: Record<string, any>
  }>
  links: Array<{
    source: string
    target: string
    label: string
    type: string
  }>
}

export interface ExtractEntitiesRequest {
  text: string
}

export interface ExtractEntitiesResponse {
  entities: Array<{
    name: string
    type: string
    properties?: Record<string, any>
  }>
  relationships: Array<{
    source: string
    target: string
    type: string
  }>
}