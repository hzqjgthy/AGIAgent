# 数据模型设计文档

## 1. 多租户与组织架构数据模型

### 1.1 租户 (Tenant)
```typescript
interface Tenant {
  id: string;                    // UUID
  name: string;                  // 租户名称
  slug: string;                  // 租户标识（用于子域名）
  plan: 'free' | 'pro' | 'enterprise';  // 订阅计划
  status: 'active' | 'suspended' | 'deleted';
  settings: TenantSettings;
  quota: TenantQuota;
  metadata: Record<string, any>;
  createdAt: Date;
  updatedAt: Date;
}

interface TenantSettings {
  timezone: string;
  locale: string;
  allowedDomains: string[];
  ssoEnabled: boolean;
  twoFactorEnabled: boolean;
  customBranding: {
    logo?: string;
    primaryColor?: string;
    customDomain?: string;
  };
}

interface TenantQuota {
  maxUsers: number;
  maxStorage: number;            // bytes
  maxDocuments: number;
  maxWorkflows: number;
  maxApiCallsPerMonth: number;
  currentUsage: QuotaUsage;
}

interface QuotaUsage {
  users: number;
  storage: number;
  documents: number;
  workflows: number;
  apiCalls: number;
}
```

### 1.2 组织架构 (Organization)
```typescript
interface Organization {
  id: string;
  tenantId: string;
  name: string;
  type: 'company' | 'department' | 'project';
  parentId?: string;             // 用于构建层级结构
  path: string;                  // /company/dept/project
  owner: string;                 // 用户ID
  members: OrganizationMember[];
  settings: OrganizationSettings;
  permissions: Permission[];
  createdAt: Date;
  updatedAt: Date;
}

interface OrganizationMember {
  userId: string;
  role: 'owner' | 'admin' | 'member' | 'guest';
  permissions: Permission[];
  joinedAt: Date;
}

interface OrganizationSettings {
  defaultPermissions: Permission[];
  inheritPermissions: boolean;
  memberVisibility: 'all' | 'admins' | 'owners';
}
```

## 2. 用户与权限模型

### 2.1 用户 (User)
```typescript
interface User {
  id: string;
  tenantId: string;
  email: string;
  username: string;
  displayName: string;
  avatar?: string;
  status: 'active' | 'inactive' | 'suspended';
  roles: Role[];
  groups: string[];              // 组ID列表
  preferences: UserPreferences;
  security: UserSecurity;
  createdAt: Date;
  updatedAt: Date;
  lastLoginAt: Date;
}

interface UserPreferences {
  theme: 'light' | 'dark' | 'auto';
  language: string;
  timezone: string;
  notifications: NotificationSettings;
  editor: EditorSettings;
}

interface NotificationSettings {
  email: boolean;
  push: boolean;
  mentions: boolean;
  workflowUpdates: boolean;
  documentComments: boolean;
}

interface EditorSettings {
  autoSave: boolean;
  spellCheck: boolean;
  fontSize: number;
  fontFamily: string;
}

interface UserSecurity {
  passwordHash?: string;
  twoFactorEnabled: boolean;
  twoFactorSecret?: string;
  recoveryCodes?: string[];
  loginAttempts: number;
  lockedUntil?: Date;
  passwordChangedAt: Date;
}
```

### 2.2 角色与权限 (Role & Permission)
```typescript
interface Role {
  id: string;
  tenantId: string;
  name: string;
  description: string;
  isSystem: boolean;             // 系统内置角色
  permissions: Permission[];
  createdAt: Date;
  updatedAt: Date;
}

interface Permission {
  id: string;
  resource: string;              // 资源类型：document, database, workflow等
  action: string;                // 操作：read, write, delete, admin等
  scope: PermissionScope;
  conditions?: PermissionCondition[];
}

interface PermissionScope {
  type: 'all' | 'organization' | 'specific';
  organizationIds?: string[];
  resourceIds?: string[];
}

interface PermissionCondition {
  field: string;
  operator: 'eq' | 'ne' | 'in' | 'contains';
  value: any;
}

// 动态权限策略
interface PermissionPolicy {
  id: string;
  tenantId: string;
  name: string;
  effect: 'allow' | 'deny';
  resources: string[];
  actions: string[];
  conditions: PolicyCondition[];
  priority: number;              // 数字越大优先级越高
}

interface PolicyCondition {
  type: 'attribute' | 'role' | 'group' | 'time' | 'custom';
  key: string;
  operator: string;
  value: any;
}
```

## 3. 文档与Block模型

### 3.1 文档 (Document)
```typescript
interface Document {
  id: string;
  tenantId: string;
  workspaceId: string;
  parentId?: string;             // 父文档ID（用于层级结构）
  title: string;
  icon?: string;
  cover?: string;
  type: 'page' | 'database' | 'template';
  content: ContentRoot;          // Block树的根节点
  metadata: DocumentMetadata;
  permissions: DocumentPermission[];
  versions: DocumentVersion[];
  comments: Comment[];
  status: 'active' | 'archived' | 'deleted';
  createdAt: Date;
  updatedAt: Date;
  createdBy: string;
  updatedBy: string;
}

interface DocumentMetadata {
  templateId?: string;
  tags: string[];
  properties: Record<string, any>;
  references: {
    documents: string[];
    databases: string[];
  };
}

interface DocumentPermission {
  userId?: string;
  roleId?: string;
  groupId?: string;
  level: 'read' | 'comment' | 'edit' | 'admin';
  grantedBy: string;
  grantedAt: Date;
}

interface DocumentVersion {
  id: string;
  version: number;
  contentHash: string;
  contentSnapshot: any;          // 完整内容快照
  changes: VersionChange[];
  createdBy: string;
  createdAt: Date;
  size: number;
}

interface VersionChange {
  type: 'insert' | 'delete' | 'update' | 'move';
  blockId?: string;
  data: any;
}
```

### 3.2 Block模型
```typescript
interface Block {
  id: string;
  type: BlockType;
  content: any;
  properties: BlockProperties;
  children: Block[];
  parentId?: string;
  position: number;
  permissions?: BlockPermission[];
  metadata: BlockMetadata;
  createdAt: Date;
  updatedAt: Date;
}

type BlockType = 
  | 'paragraph'
  | 'heading1' | 'heading2' | 'heading3'
  | 'bulletList' | 'numberedList' | 'todoList'
  | 'quote' | 'code' | 'divider'
  | 'table' | 'database'
  | 'image' | 'video' | 'file'
  | 'callout' | 'toggle' | 'syncBlock'
  | 'embed' | 'bookmark' | 'equation'
  | 'mention' | 'comment' | 'reaction';

interface BlockProperties {
  color?: string;
  backgroundColor?: string;
  textAlign?: 'left' | 'center' | 'right';
  checked?: boolean;            // 用于todo
  language?: string;            // 用于代码块
  url?: string;                 // 用于链接、嵌入
  caption?: string;
}

interface BlockMetadata {
  createdBy: string;
  updatedBy: string;
  version: number;
  deletedAt?: Date;
  locked?: boolean;
  lockReason?: string;
}

interface BlockPermission {
  userId: string;
  level: 'read' | 'edit';
}

// 富文本内容格式
interface TextContent {
  text: string;
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
  strikeThrough?: boolean;
  code?: boolean;
  color?: string;
  backgroundColor?: string;
  link?: string;
  mention?: {
    type: 'user' | 'document' | 'database';
    id: string;
    text: string;
  };
}

// 表格Block
interface TableBlock extends Block {
  type: 'table';
  content: {
    rows: TableRow[];
    columns: TableColumn[];
    withHeaderRow: boolean;
  };
}

interface TableRow {
  id: string;
  cells: TableCell[];
}

interface TableCell {
  blockId: string;              // 单元格内嵌套的Block ID
}

interface TableColumn {
  id: string;
  type: 'text' | 'number' | 'select' | 'multiSelect' | 'date' | 'person';
  name: string;
  width?: number;
}

// 数据库Block
interface DatabaseBlock extends Block {
  type: 'database';
  content: {
    title: string;
    description?: string;
    schema: DatabaseSchema;
    views: DatabaseView[];
    data: DatabaseRow[];
  };
}

interface DatabaseSchema {
  properties: PropertySchema[];
  relations: RelationSchema[];
}

interface PropertySchema {
  id: string;
  name: string;
  type: PropertyType;
  config: PropertyConfig;
}

type PropertyType =
  | 'title'
  | 'text'
  | 'number'
  | 'select'
  | 'multiSelect'
  | 'date'
  | 'person'
  | 'files'
  | 'checkbox'
  | 'url'
  | 'email'
  | 'phone'
  | 'formula'
  | 'relation'
  | 'rollup'
  | 'createdTime'
  | 'createdBy'
  | 'lastEditedTime'
  | 'lastEditedBy';

interface PropertyConfig {
  options?: SelectOption[];
  defaultValue?: any;
  formula?: FormulaConfig;
  relation?: RelationConfig;
  rollup?: RollupConfig;
  numberFormat?: 'number' | 'percent' | 'currency';
  dateFormat?: string;
}

interface SelectOption {
  id: string;
  name: string;
  color: string;
}

interface FormulaConfig {
  expression: string;
  type: 'string' | 'number' | 'boolean' | 'date';
}

interface RelationConfig {
  databaseId: string;
  propertyId: string;
  dualPropertyId?: string;      // 双向关联的属性ID
  type: 'single' | 'multi';
}

interface RollupConfig {
  relationPropertyId: string;
  rollupPropertyId: string;
  function: 'count' | 'sum' | 'avg' | 'min' | 'max' | 'range' | 'showOriginal';
}

interface RelationSchema {
  id: string;
  from: {
    databaseId: string;
    propertyId: string;
  };
  to: {
    databaseId: string;
    propertyId: string;
  };
  type: 'oneToOne' | 'oneToMany' | 'manyToMany';
}

interface DatabaseRow {
  id: string;
  values: Record<string, any>;
  createdBy: string;
  createdAt: Date;
  updatedBy: string;
  updatedAt: Date;
  archived: boolean;
}

interface DatabaseView {
  id: string;
  name: string;
  type: ViewType;
  sort?: ViewSort[];
  filter?: ViewFilter[];
  groupBy?: string;
  properties: Record<string, ViewPropertyConfig>;
}

type ViewType = 'table' | 'board' | 'calendar' | 'list' | 'gallery';

interface ViewSort {
  propertyId: string;
  direction: 'asc' | 'desc';
}

interface ViewFilter {
  propertyId: string;
  operator: FilterOperator;
  value: any;
  condition?: 'and' | 'or';
}

type FilterOperator =
  | 'equals' | 'doesNotEqual'
  | 'contains' | 'doesNotContain'
  | 'startsWith' | 'endsWith'
  | 'isEmpty' | 'isNotEmpty'
  | 'greaterThan' | 'lessThan'
  | 'after' | 'before'
  | 'pastWeek' | 'pastMonth' | 'pastYear'
  | 'nextWeek' | 'nextMonth' | 'nextYear';

interface ViewPropertyConfig {
  visible: boolean;
  width?: number;
}
```

## 4. 实时协作模型

### 4.1 协作会话 (CollaborationSession)
```typescript
interface CollaborationSession {
  id: string;
  documentId: string;
  participants: Participant[];
  cursorPositions: Record<string, CursorPosition>;
  activeBlocks: Record<string, Set<string>>;  // blockId -> userIds
  presence: Record<string, PresenceStatus>;
  startedAt: Date;
  lastActivityAt: Date;
}

interface Participant {
  userId: string;
  userName: string;
  userColor: string;
  socketId: string;
  joinedAt: Date;
  lastHeartbeat: Date;
}

interface CursorPosition {
  blockId: string;
  offset: number;
  selection?: SelectionRange;
}

interface SelectionRange {
  startBlockId: string;
  startOffset: number;
  endBlockId: string;
  endOffset: number;
}

interface PresenceStatus {
  status: 'online' | 'away' | 'offline';
  lastSeen: Date;
  currentBlockId?: string;
}
```

### 4.2 操作记录 (Operation)
```typescript
interface Operation {
  id: string;
  documentId: string;
  type: 'insert' | 'delete' | 'update' | 'move';
  userId: string;
  sessionId: string;
  timestamp: Date;
  data: {
    blockId: string;
    parentId?: string;
    position?: number;
    content?: any;
    properties?: any;
  };
  applied: boolean;
  version: number;
}

// CRDT操作格式（基于Yjs）
interface CRDTOperation {
  type: 'insert' | 'delete' | 'update';
  path: string[];                // JSON路径到目标节点
  value?: any;
  length?: number;               // 用于delete
  clientId: string;
  clock: number;                 // 逻辑时钟
}
```

## 5. 评论与反馈模型

### 5.1 评论 (Comment)
```typescript
interface Comment {
  id: string;
  documentId: string;
  blockId?: string;
  threadId?: string;             // 用于回复线程
  parentId?: string;             // 用于回复嵌套
  content: CommentContent;
  author: CommentAuthor;
  reactions: Reaction[];
  status: 'active' | 'resolved' | 'deleted';
  resolvedBy?: string;
  resolvedAt?: Date;
  mentions: string[];            // 提及的用户ID
  createdAt: Date;
  updatedAt: Date;
}

interface CommentContent {
  text: string;
  format: TextContent[];
}

interface CommentAuthor {
  userId: string;
  userName: string;
  userAvatar?: string;
}

interface Reaction {
  emoji: string;
  users: string[];              // 用户ID列表
  count: number;
}
```

## 6. 工作流模型

### 6.1 工作流定义 (WorkflowDefinition)
```typescript
interface WorkflowDefinition {
  id: string;
  tenantId: string;
  name: string;
  description: string;
  version: number;
  status: 'draft' | 'active' | 'archived';
  trigger: WorkflowTrigger;
  nodes: WorkflowNode[];
  connections: Connection[];
  variables: WorkflowVariable[];
  settings: WorkflowSettings;
  permissions: WorkflowPermission[];
  createdBy: string;
  createdAt: Date;
  updatedAt: Date;
}

interface WorkflowTrigger {
  type: 'webhook' | 'schedule' | 'document' | 'manual' | 'event';
  config: TriggerConfig;
}

interface TriggerConfig {
  // Webhook触发器
  webhook?: {
    path: string;
    method: 'GET' | 'POST' | 'PUT' | 'DELETE';
    headers?: Record<string, string>;
  };
  
  // 定时触发器
  schedule?: {
    cron: string;
    timezone: string;
  };
  
  // 文档触发器
  document?: {
    databaseId: string;
    condition: TriggerCondition;
  };
  
  // 事件触发器
  event?: {
    eventType: string;
    source: string;
  };
}

interface TriggerCondition {
  propertyId: string;
  operator: string;
  value: any;
}

interface WorkflowNode {
  id: string;
  type: NodeType;
  position: { x: number; y: number };
  config: NodeConfig;
  retryPolicy?: RetryPolicy;
  timeout?: number;
}

type NodeType =
  | 'start'
  | 'end'
  | 'action'
  | 'condition'
  | 'approval'
  | 'delay'
  | 'parallel'
  | 'merge'
  | 'apiCall'
  | 'script'
  | 'notification'
  | 'transform';

interface NodeConfig {
  name: string;
  description?: string;
  
  // 动作节点配置
  action?: {
    type: 'create' | 'update' | 'delete' | 'query';
    target: string;
    data: any;
  };
  
  // 条件节点配置
  condition?: {
    expression: string;
    rules: ConditionRule[];
    logic: 'and' | 'or';
  };
  
  // 审批节点配置
  approval?: {
    approvers: string[];        // 用户ID或角色ID
    approvalType: 'any' | 'all' | 'percentage';
    minApprovals?: number;
    timeout?: number;
    autoApprove?: boolean;
  };
  
  // API调用配置
  apiCall?: {
    url: string;
    method: string;
    headers?: Record<string, string>;
    body?: any;
    authentication?: AuthConfig;
  };
  
  // 脚本节点配置
  script?: {
    language: 'javascript' | 'python' | 'typescript';
    code: string;
    timeout?: number;
  };
  
  // 延迟节点配置
  delay?: {
    duration: number;
    unit: 'seconds' | 'minutes' | 'hours' | 'days';
  };
}

interface ConditionRule {
  field: string;
  operator: string;
  value: any;
}

interface AuthConfig {
  type: 'none' | 'basic' | 'bearer' | 'oauth2' | 'api_key';
  credentials?: any;
}

interface RetryPolicy {
  maxAttempts: number;
  backoffStrategy: 'fixed' | 'exponential' | 'linear';
  initialDelay: number;
  maxDelay: number;
}

interface Connection {
  id: string;
  sourceNodeId: string;
  targetNodeId: string;
  sourceHandle?: string;
  targetHandle?: string;
  condition?: string;
}

interface WorkflowVariable {
  id: string;
  name: string;
  type: 'string' | 'number' | 'boolean' | 'object' | 'array';
  defaultValue?: any;
  description?: string;
}

interface WorkflowSettings {
  idempotencyKey?: string;      // 幂等性键
  compensationEnabled: boolean;
  timeout: number;
  errorHandling: 'stop' | 'continue' | 'retry';
}

interface WorkflowPermission {
  userId?: string;
  roleId?: string;
  level: 'view' | 'execute' | 'edit' | 'admin';
}
```

### 6.2 工作流实例 (WorkflowInstance)
```typescript
interface WorkflowInstance {
  id: string;
  workflowId: string;
  workflowVersion: number;
  status: InstanceStatus;
  triggerData: any;
  currentNodeId?: string;
  executionHistory: ExecutionStep[];
  variables: Record<string, any>;
  error?: ExecutionError;
  startedAt: Date;
  completedAt?: Date;
  duration?: number;
  retryCount: number;
}

type InstanceStatus =
  | 'pending'
  | 'running'
  | 'waiting'    // 等待审批或延迟
  | 'completed'
  | 'failed'
  | 'cancelled'
  | 'compensating';

interface ExecutionStep {
  stepId: string;
  nodeId: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped';
  input: any;
  output?: any;
  error?: string;
  startedAt: Date;
  completedAt?: Date;
  duration?: number;
}

interface ExecutionError {
  code: string;
  message: string;
  details?: any;
  nodeId: string;
  occurredAt: Date;
}

// 补偿事务记录
interface CompensationRecord {
  instanceId: string;
  stepId: string;
  nodeId: string;
  compensationNodeId: string;
  status: 'pending' | 'completed' | 'failed';
  originalData: any;
  compensatingData?: any;
  executedAt?: Date;
}
```

## 7. 审计日志模型

### 7.1 审计事件 (AuditEvent)
```typescript
interface AuditEvent {
  id: string;
  tenantId: string;
  eventType: AuditEventType;
  category: AuditCategory;
  actor: AuditActor;
  resource: AuditResource;
  action: string;
  details: AuditDetails;
  result: AuditResult;
  metadata: Record<string, any>;
  timestamp: Date;
  ipAddress?: string;
  userAgent?: string;
  sessionId?: string;
}

type AuditEventType =
  | 'user.login'
  | 'user.logout'
  | 'user.created'
  | 'user.updated'
  | 'user.deleted'
  | 'permission.granted'
  | 'permission.revoked'
  | 'document.created'
  | 'document.updated'
  | 'document.deleted'
  | 'document.shared'
  | 'database.created'
  | 'database.updated'
  | 'workflow.started'
  | 'workflow.completed'
  | 'workflow.failed'
  | 'api.called'
  | 'data.exported'
  | 'settings.changed';

type AuditCategory =
  | 'authentication'
  | 'authorization'
  | 'data_access'
  | 'data_modification'
  | 'workflow'
  | 'system'
  | 'compliance';

interface AuditActor {
  type: 'user' | 'system' | 'api' | 'service';
  id: string;
  name: string;
}

interface AuditResource {
  type: 'user' | 'document' | 'database' | 'workflow' | 'tenant' | 'organization';
  id: string;
  name: string;
  path?: string;
}

interface AuditDetails {
  changes?: Record<string, { from: any; to: any }>;
  previousValues?: Record<string, any>;
  newValues?: Record<string, any>;
  reason?: string;
  affectedUsers?: string[];
}

interface AuditResult {
  status: 'success' | 'failure' | 'partial';
  errorCode?: string;
  errorMessage?: string;
}
```

## 8. 搜索模型

### 8.1 搜索索引 (SearchIndex)
```typescript
interface SearchIndex {
  id: string;
  tenantId: string;
  type: 'document' | 'database_row' | 'comment' | 'attachment';
  resourceId: string;
  title: string;
  content: string;
  metadata: SearchMetadata;
  permissions: string[];        // 可访问的用户/角色ID
  tags: string[];
  createdAt: Date;
  updatedAt: Date;
  indexedAt: Date;
}

interface SearchMetadata {
  authorId: string;
  authorName: string;
  documentId?: string;
  databaseId?: string;
  parentId?: string;
  mimeType?: string;
  fileSize?: number;
  properties: Record<string, any>;
}

interface SearchResult {
  index: SearchIndex;
  score: number;
  highlights: SearchHighlight[];
  snippet?: string;
}

interface SearchHighlight {
  field: string;
  fragments: string[];
}

interface SearchQuery {
  tenantId: string;
  userId: string;
  query: string;
  filters: SearchFilter[];
  sort: SearchSort[];
  pagination: {
    page: number;
    pageSize: number;
  };
  context?: {
    documentId?: string;
    databaseId?: string;
  };
}

interface SearchFilter {
  field: string;
  operator: string;
  value: any;
}

interface SearchSort {
  field: string;
  direction: 'asc' | 'desc';
}
```

## 9. 通知模型

### 9.1 通知 (Notification)
```typescript
interface Notification {
  id: string;
  tenantId: string;
  userId: string;
  type: NotificationType;
  title: string;
  message: string;
  data: NotificationData;
  priority: 'low' | 'normal' | 'high' | 'urgent';
  status: 'unread' | 'read' | 'archived';
  channels: NotificationChannel[];
  actionUrl?: string;
  expiresAt?: Date;
  createdAt: Date;
  readAt?: Date;
}

type NotificationType =
  | 'mention'
  | 'comment'
  | 'approval_request'
  | 'approval_response'
  | 'workflow_completed'
  | 'workflow_failed'
  | 'document_shared'
  | 'system_update'
  | 'reminder';

interface NotificationData {
  source: {
    type: 'document' | 'database' | 'workflow' | 'user';
    id: string;
    name: string;
  };
  actor?: {
    userId: string;
    userName: string;
  };
  metadata: Record<string, any>;
}

type NotificationChannel = 'email' | 'push' | 'in_app';
```

## 10. API密钥与集成模型

### 10.1 API密钥 (ApiKey)
```typescript
interface ApiKey {
  id: string;
  tenantId: string;
  name: string;
  keyHash: string;              // 哈希后的密钥
  prefix: string;               // 密钥前缀（用于识别）
  scopes: ApiScope[];
  permissions: Permission[];
  userId?: string;              // 创建者
  lastUsed?: Date;
  expiresAt?: Date;
  status: 'active' | 'revoked' | 'expired';
  rateLimit: {
    requestsPerMinute: number;
    requestsPerHour: number;
    requestsPerDay: number;
  };
  usage: ApiKeyUsage;
  createdAt: Date;
  revokedAt?: Date;
}

type ApiScope =
  | 'documents:read'
  | 'documents:write'
  | 'databases:read'
  | 'databases:write'
  | 'workflows:execute'
  | 'users:read'
  | 'search:query';

interface ApiKeyUsage {
  totalRequests: number;
  lastReset: Date;
  dailyRequests: number;
  hourlyRequests: number;
}
```

### 10.2 Webhook (Webhook)
```typescript
interface Webhook {
  id: string;
  tenantId: string;
  name: string;
  url: string;
  events: string[];
  secret: string;               // 用于签名验证
  headers?: Record<string, string>;
  status: 'active' | 'paused';
  retryPolicy: {
    enabled: boolean;
    maxRetries: number;
    retryInterval: number;
  };
  lastTriggered?: Date;
  successCount: number;
  failureCount: number;
  createdBy: string;
  createdAt: Date;
  updatedAt: Date;
}

interface WebhookDelivery {
  id: string;
  webhookId: string;
  eventId: string;
  payload: any;
  responseStatus?: number;
  responseBody?: string;
  attempt: number;
  status: 'pending' | 'success' | 'failed';
  deliveredAt?: Date;
  nextRetryAt?: Date;
}
```

## 数据库设计总结

### PostgreSQL表（结构化数据）
- tenants, organizations, users, roles
- documents, document_versions
- databases, database_views, database_rows
- workflow_definitions, workflow_instances
- audit_events
- api_keys, webhooks

### MongoDB集合（文档型数据）
- document_blocks              // Block树结构
- collaboration_sessions       // 实时会话状态
- operations                   // CRDT操作日志
- comments                     // 评论数据

### Redis数据结构（缓存与会话）
- 用户会话: `session:{userId}`
- 在线用户: `online:tenant:{tenantId}`
- 文档锁: `lock:document:{docId}`
- 权限缓存: `perm:{userId}:{resourceId}`
- 速率限制: `ratelimit:{apiKeyId}:{window}`

### Elasticsearch索引（搜索）
- search_index_*              // 按租户分片
  - 每个租户独立的索引
  - 支持权限过滤
  - 支持全文检索和高亮

---

**文档版本**: 1.0  
**最后更新**: 2025-01-21  
**维护者**: CollabFlow Team

