import {
  Entity,
  PrimaryColumn,
  Column,
  CreateDateColumn,
  UpdateDateColumn,
  OneToMany,
  Index,
  ManyToMany,
  JoinTable,
} from 'typeorm';

/**
 * 用户状态枚举
 */
export enum UserStatus {
  ACTIVE = 'active',
  INVITED = 'invited',
  SUSPENDED = 'suspended',
  DELETED = 'deleted',
}

/**
 * 用户实体
 */
@Entity('users')
@Index(['email', 'deletedAt'], { unique: true })
@Index(['tenantId', 'deletedAt'])
export class User {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'organization_id', nullable: true })
  organizationId: string;

  @Column()
  email: string;

  @Column({ name: 'email_verified', default: false })
  emailVerified: boolean;

  @Column({ name: 'password_hash' })
  passwordHash: string;

  @Column({ name: 'full_name' })
  fullName: string;

  @Column({ name: 'first_name' })
  firstName: string;

  @Column({ name: 'last_name' })
  lastName: string;

  @Column({ name: 'avatar_url', nullable: true })
  avatarUrl: string;

  @Column({ name: 'phone_number', nullable: true })
  phoneNumber: string;

  @Column({ name: 'phone_verified', default: false })
  phoneVerified: boolean;

  @Column({ name: 'timezone', default: 'UTC' })
  timezone: string;

  @Column({ name: 'locale', default: 'en' })
  locale: string;

  @Column({
    type: 'enum',
    enum: UserStatus,
    default: UserStatus.ACTIVE,
  })
  status: UserStatus;

  @Column({ name: 'last_login_at', nullable: true })
  lastLoginAt: Date;

  @Column({ name: 'last_login_ip', nullable: true })
  lastLoginIp: string;

  @Column({ name: 'mfa_enabled', default: false })
  mfaEnabled: boolean;

  @Column({ name: 'mfa_secret', nullable: true })
  mfaSecret: string;

  @Column({ name: 'mfa_backup_codes', type: 'json', nullable: true })
  mfaBackupCodes: string[];

  @Column({ type: 'json', nullable: true })
  preferences: {
    // 通知偏好
    notifications?: {
      email: boolean;
      push: boolean;
      desktop: boolean;
      digest: 'immediate' | 'daily' | 'weekly';
    };
    // 编辑器偏好
    editor?: {
      theme: 'light' | 'dark' | 'auto';
      fontSize: number;
      fontFamily: string;
      lineNumbers: boolean;
      wordWrap: boolean;
    };
    // 其他偏好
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
 * 角色实体
 */
@Entity('roles')
@Index(['tenantId', 'name'], { unique: true })
export class Role {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column()
  name: string;

  @Column({ type: 'text', nullable: true })
  description: string;

  @Column({ name: 'is_system', default: false })
  isSystem: boolean;

  @Column({ name: 'is_default', default: false })
  isDefault: boolean;

  @Column({ type: 'json' })
  permissions: string[];

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 用户角色关系
 */
@Entity('user_roles')
@Index(['userId', 'roleId'], { unique: true })
export class UserRole {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column({ name: 'role_id' })
  roleId: string;

  @Column({ name: 'assigned_by' })
  assignedBy: string;

  @Column({ name: 'expires_at', nullable: true })
  expiresAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}

/**
 * API 密钥实体
 */
@Entity('api_keys')
@Index(['userId', 'deletedAt'])
@Index(['keyHash'])
export class ApiKey {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column()
  name: string;

  @Column({ name: 'key_prefix' })
  keyPrefix: string; // 显示给用户的前缀

  @Column({ name: 'key_hash' })
  keyHash: string; // 哈希后的完整密钥

  @Column({ name: 'last_used_at', nullable: true })
  lastUsedAt: Date;

  @Column({ name: 'expires_at', nullable: true })
  expiresAt: Date;

  @Column({ type: 'json' })
  scopes: string[]; // 权限范围

  @Column({ name: 'is_active', default: true })
  isActive: boolean;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 会话实体
 */
@Entity('sessions')
@Index(['userId', 'deletedAt'])
export class Session {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'user_id' })
  userId: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'ip_address' })
  ipAddress: string;

  @Column({ name: 'user_agent' })
  userAgent: string;

  @Column({ name: 'device_info', type: 'json', nullable: true })
  deviceInfo: {
    type: 'desktop' | 'mobile' | 'tablet';
    os: string;
    browser: string;
  };

  @Column({ name: 'location', type: 'json', nullable: true })
  location: {
    country: string;
    city: string;
    latitude: number;
    longitude: number;
  };

  @Column({ name: 'last_activity_at' })
  lastActivityAt: Date;

  @Column({ name: 'expires_at' })
  expiresAt: Date;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}