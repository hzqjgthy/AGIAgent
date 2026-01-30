import {
  Entity,
  PrimaryColumn,
  Column,
  CreateDateColumn,
  UpdateDateColumn,
  OneToMany,
  Index,
} from 'typeorm';

/**
 * 租户状态枚举
 */
export enum TenantStatus {
  ACTIVE = 'active',
  SUSPENDED = 'suspended',
  DELETED = 'deleted',
  TRIAL = 'trial',
}

/**
 * 租户计划枚举
 */
export enum TenantPlan {
  FREE = 'free',
  STARTER = 'starter',
  PROFESSIONAL = 'professional',
  ENTERPRISE = 'enterprise',
  CUSTOM = 'custom',
}

/**
 * 租户实体
 * 多租户系统的核心，实现租户隔离
 */
@Entity('tenants')
@Index(['status', 'deletedAt'])
export class Tenant {
  @PrimaryColumn()
  id: string;

  @Column()
  name: string;

  @Column({ unique: true })
  slug: string; // 用于子域名，如 tenant.example.com

  @Column({ name: 'logo_url', nullable: true })
  logoUrl: string;

  @Column({
    type: 'enum',
    enum: TenantStatus,
    default: TenantStatus.TRIAL,
  })
  status: TenantStatus;

  @Column({
    type: 'enum',
    enum: TenantPlan,
    default: TenantPlan.FREE,
  })
  plan: TenantPlan;

  @Column({ type: 'json' })
  quota: {
    // 用户数量限制
    maxUsers: number;
    // 存储空间限制（字节）
    maxStorage: number;
    // 每月 API 调用限制
    maxApiCallsPerMonth: number;
    // 文档数量限制
    maxDocuments: number;
    // 数据库数量限制
    maxDatabases: number;
    // 工作流数量限制
    maxWorkflows: number;
    // 附件大小限制（字节）
    maxAttachmentSize: number;
    // 同时在线用户限制
    maxConcurrentUsers: number;
  };

  @Column({ type: 'json' })
  usage: {
    // 当前用户数量
    users: number;
    // 当前存储使用量（字节）
    storage: number;
    // 本月 API 调用次数
    apiCallsThisMonth: number;
    // 当前文档数量
    documents: number;
    // 当前数据库数量
    databases: number;
    // 当前工作流数量
    workflows: number;
  };

  @Column({ type: 'json', nullable: true })
  settings: {
    // 允许用户注册
    allowUserRegistration: boolean;
    // 需要邮箱验证
    requireEmailVerification: boolean;
    // 允许 SSO
    allowSSO: boolean;
    // SAML 配置
    saml?: {
      enabled: boolean;
      idpUrl: string;
      idpCert: string;
      spUrl: string;
    };
    // 自定义域名
    customDomain?: string;
    // 自定义品牌
    branding?: {
      primaryColor: string;
      logoUrl: string;
      faviconUrl: string;
    };
    // 安全策略
    security?: {
      passwordMinLength: number;
      passwordRequireUppercase: boolean;
      passwordRequireLowercase: boolean;
      passwordRequireNumbers: boolean;
      passwordRequireSpecialChars: boolean;
      sessionTimeout: number; // 分钟
      mfaRequired: boolean;
    };
    // 合规设置
    compliance?: {
      dataRetention: number; // 天
      auditLogRetention: number; // 天
      gdprEnabled: boolean;
    };
  };

  @Column({ name: 'subscription_id', nullable: true })
  subscriptionId: string;

  @Column({ name: 'trial_ends_at', nullable: true })
  trialEndsAt: Date;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 组织实体
 * 租户下的组织结构（公司-部门-项目）
 */
@Entity('organizations')
@Index(['tenantId', 'parentId', 'deletedAt'])
export class Organization {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'parent_id', nullable: true })
  parentId: string;

  @Column({
    type: 'enum',
    enum: ['company', 'department', 'team', 'project'],
  })
  type: 'company' | 'department' | 'team' | 'project';

  @Column()
  name: string;

  @Column({ name: 'code', nullable: true })
  code: string; // 组织代码，唯一标识

  @Column({ type: 'text', nullable: true })
  description: string;

  @Column({ name: 'owner_id' })
  ownerId: string;

  @Column({ name: 'icon_url', nullable: true })
  iconUrl: string;

  @Column({ name: 'color', nullable: true })
  color: string;

  @Column({ type: 'json', nullable: true })
  metadata: {
    // 部门特定信息
    department?: {
      headId: string;
      costCenter: string;
    };
    // 项目特定信息
    project?: {
      startDate: Date;
      endDate: Date;
      budget: number;
      priority: 'low' | 'medium' | 'high';
      status: 'planning' | 'active' | 'on_hold' | 'completed' | 'cancelled';
    };
    // 其他元数据
    [key: string]: any;
  };

  @Column({ name: 'is_active', default: true })
  isActive: boolean;

  @Column({ name: 'archived_at', nullable: true })
  archivedAt: Date;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 组织成员关系
 */
@Entity('organization_members')
@Index(['organizationId', 'userId'], { unique: true })
@Index(['tenantId'])
export class OrganizationMember {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'organization_id' })
  organizationId: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({
    type: 'enum',
    enum: ['owner', 'admin', 'member', 'guest'],
    default: 'member',
  })
  role: 'owner' | 'admin' | 'member' | 'guest';

  @Column({ name: 'job_title', nullable: true })
  jobTitle: string;

  @Column({ name: 'joined_at' })
  joinedAt: Date;

  @Column({ name: 'invited_by', nullable: true })
  invitedBy: string;

  @Column({ name: 'is_active', default: true })
  isActive: boolean;

  @Column({ name: 'left_at', nullable: true })
  leftAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}