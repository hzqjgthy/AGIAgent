import {
  Entity,
  PrimaryColumn,
  Column,
  CreateDateColumn,
  Index,
} from 'typeorm';

/**
 * 审计日志实体
 * 用于合规性和安全审计
 */
@Entity('audit_logs')
@Index(['tenantId', 'createdAt'])
@Index(['resourceType', 'resourceId'])
@Index(['userId', 'createdAt'])
export class AuditLog {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'user_id', nullable: true })
  userId: string; // 可能为 null，表示系统操作

  @Column({ name: 'session_id', nullable: true })
  sessionId: string;

  @Column()
  action: string; // create, read, update, delete, login, logout, share, export, etc.

  @Column({ name: 'resource_type' })
  resourceType: string; // document, block, database, workflow, user, etc.

  @Column({ name: 'resource_id' })
  resourceId: string;

  @Column({ type: 'text', nullable: true })
  description: string;

  @Column({ type: 'json' })
  changes: {
    // 修改前的值
    before?: Record<string, any>;
    // 修改后的值
    after?: Record<string, any>;
    // 差异
    diff?: Array<{
      field: string;
      oldValue: any;
      newValue: any;
    }>;
  };

  @Column({ type: 'json' })
  context: {
    ipAddress: string;
    userAgent: string;
    referer?: string;
    requestId?: string;
    traceId?: string;
    // 操作上下文
    metadata?: Record<string, any>;
  };

  @Column({ name: 'is_sensitive', default: false })
  isSensitive: boolean;

  @Column({ name: 'retention_days', default: 90 })
  retentionDays: number;

  @Column({ type: 'json', nullable: true })
  compliance: {
    // GDPR 相关
    dataSubjectRequest?: boolean;
    // SOC2 相关
    soc2Relevant?: boolean;
    // HIPAA 相关
    phiInvolved?: boolean;
    // 其他合规标记
    [key: string]: any;
  };

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}

/**
 * 权限实体
 * 细粒度权限控制
 */
@Entity('permissions')
@Index(['tenantId', 'resourceType', 'resourceId'])
@Index(['subjectType', 'subjectId'])
export class Permission {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'subject_type' })
  subjectType: 'user' | 'role' | 'organization' | 'public';

  @Column({ name: 'subject_id' })
  subjectId: string;

  @Column({ name: 'resource_type' })
  resourceType: 'document' | 'block' | 'database' | 'field' | 'workflow' | 'workspace';

  @Column({ name: 'resource_id' })
  resourceId: string;

  @Column({
    type: 'enum',
    enum: ['none', 'read', 'comment', 'edit', 'admin', 'owner'],
    default: 'read',
  })
  level: 'none' | 'read' | 'comment' | 'edit' | 'admin' | 'owner';

  @Column({ type: 'json', nullable: true })
  restrictions: {
    // 字段级权限
    fields?: string[];
    // 行级权限（数据库）
    rows?: string[];
    // 时间限制
    expiresAt?: Date;
    // IP 限制
    allowedIps?: string[];
    // 其他限制
    [key: string]: any;
  };

  @Column({ name: 'inherited', default: false })
  inherited: boolean;

  @Column({ name: 'granted_by' })
  grantedBy: string;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 通知实体
 */
@Entity('notifications')
@Index(['userId', 'read', 'createdAt'])
@Index(['tenantId', 'createdAt'])
export class Notification {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column()
  type: string; // mention, comment, approval, workflow, system, etc.

  @Column()
  title: string;

  @Column({ type: 'text' })
  message: string;

  @Column({ type: 'json' })
  data: {
    // 相关资源
    resourceType: string;
    resourceId: string;
    // 触发用户
    triggeredBy?: string;
    // 动作
    action?: string;
    // 额外数据
    metadata?: Record<string, any>;
  };

  @Column({ default: false })
  read: boolean;

  @Column({ name: 'read_at', nullable: true })
  readAt: Date;

  @Column({ type: 'json' })
  delivery: {
    email: boolean;
    push: boolean;
    desktop: boolean;
    sentAt?: Date;
  };

  @Column({ name: 'expires_at', nullable: true })
  expiresAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}

/**
 * 搜索索引实体
 */
@Entity('search_index')
@Index(['tenantId', 'resourceType', 'deletedAt'])
@Index(['documentId'])
export class SearchIndex {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'resource_type' })
  resourceType: 'document' | 'block' | 'database_row' | 'comment';

  @Column({ name: 'resource_id' })
  resourceId: string;

  @Column({ name: 'document_id', nullable: true })
  documentId: string;

  @Column({ type: 'text' })
  content: string;

  @Column({ type: 'json' })
  metadata: {
    title?: string;
    author?: string;
    tags?: string[];
    createdAt?: Date;
    updatedAt?: Date;
    // 权限信息
    permissions?: {
      read: string[];
      edit: string[];
    };
    // 其他元数据
    [key: string]: any;
  };

  @Column({ type: 'json' })
  vector?: {
    // 文本向量（用于语义搜索）
    embedding?: number[];
    // 稀疏向量
    sparse?: Record<string, number>;
  };

  @Column({ type: 'json' })
  facets: {
    // 用于聚合筛选
    type: string;
    tags: string[];
    author: string;
    dateRange: {
      start: Date;
      end: Date;
    };
    [key: string]: any;
  };

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 附件实体
 */
@Entity('attachments')
@Index(['tenantId', 'deletedAt'])
@Index(['uploadedBy'])
export class Attachment {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'uploaded_by' })
  uploadedBy: string;

  @Column()
  filename: string;

  @Column({ name: 'original_filename' })
  originalFilename: string;

  @Column()
  mimetype: string;

  @Column({ name: 'file_size' })
  fileSize: number;

  @Column({ name: 'storage_provider' })
  storageProvider: 'local' | 's3' | 'azure' | 'gcs';

  @Column({ name: 'storage_path' })
  storagePath: string;

  @Column({ name: 'url' })
  url: string;

  @Column({ name: 'thumbnail_url', nullable: true })
  thumbnailUrl: string;

  @Column({ type: 'json', nullable: true })
  metadata: {
    // 图片元数据
    image?: {
      width: number;
      height: number;
      format: string;
    };
    // 视频元数据
    video?: {
      duration: number;
      width: number;
      height: number;
      codec: string;
    };
    // 文档元数据
    document?: {
      pageCount: number;
      author: string;
      subject: string;
    };
    // 其他元数据
    [key: string]: any;
  };

  @Column({ type: 'json' })
  usage: {
    // 被引用的地方
    references: Array<{
      type: 'document' | 'block' | 'comment';
      id: string;
    }>;
  };

  @Column({ name: 'is_public', default: false })
  isPublic: boolean;

  @Column({ name: 'public_token', nullable: true })
  publicToken: string;

  @Column({ name: 'expires_at', nullable: true })
  expiresAt: Date;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * Webhook 实体
 */
@Entity('webhooks')
@Index(['tenantId', 'deletedAt'])
@Index(['secretHash'])
export class Webhook {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column()
  name: string;

  @Column()
  url: string;

  @Column({ name: 'secret_hash' })
  secretHash: string;

  @Column({ type: 'json' })
  events: string[]; // document.created, document.updated, workflow.completed, etc.

  @Column({ type: 'json', nullable: true })
  config: {
    // 请求头
    headers?: Record<string, string>;
    // 超时时间（秒）
    timeout?: number;
    // 重试配置
    retryConfig?: {
      maxRetries: number;
      backoffMultiplier: number;
      initialDelay: number;
    };
    // 签名方法
    signatureMethod?: 'hmac_sha256' | 'hmac_sha512';
    // 其他配置
    [key: string]: any;
  };

  @Column({ name: 'is_active', default: true })
  isActive: boolean;

  @Column({ name: 'last_triggered_at', nullable: true })
  lastTriggeredAt: Date;

  @Column({ name: 'trigger_count', default: 0 })
  triggerCount: number;

  @Column({ name: 'failure_count', default: 0 })
  failureCount: number;

  @Column({ name: 'created_by' })
  createdBy: string;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * Webhook 日志实体
 */
@Entity('webhook_logs')
@Index(['webhookId', 'createdAt'])
export class WebhookLog {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'webhook_id' })
  webhookId: string;

  @Column({ name: 'event_type' })
  eventType: string;

  @Column({ type: 'json' })
  payload: any;

  @Column({
    type: 'enum',
    enum: ['pending', 'success', 'failed', 'retrying'],
    default: 'pending',
  })
  status: string;

  @Column({ name: 'response_code', nullable: true })
  responseCode: number;

  @Column({ name: 'response_body', type: 'text', nullable: true })
  responseBody: string;

  @Column({ name: 'error_message', type: 'text', nullable: true })
  errorMessage: string;

  @Column({ name: 'retry_count', default: 0 })
  retryCount: number;

  @Column({ name: 'next_retry_at', nullable: true })
  nextRetryAt: Date;

  @Column({ name: 'duration', nullable: true })
  duration: number; // 毫秒

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}