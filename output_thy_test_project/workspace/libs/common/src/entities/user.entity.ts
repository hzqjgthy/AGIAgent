import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn, ManyToOne, JoinColumn, ManyToMany, JoinTable } from 'typeorm';
import { Tenant } from './tenant.entity';

/**
 * 用户实体
 * 支持多租户和细粒度权限控制
 */
@Entity('users')
export class User {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'uuid' })
  tenantId: string;

  @Column({ type: 'varchar', length: 255 })
  email: string;

  @Column({ type: 'varchar', length: 100 })
  username: string;

  @Column({ type: 'varchar', length: 255 })
  displayName: string;

  @Column({ type: 'varchar', length: 500, nullable: true })
  avatar: string;

  @Column({
    type: 'enum',
    enum: ['active', 'inactive', 'suspended'],
    default: 'active'
  })
  status: string;

  @Column({ type: 'jsonb', default: [] })
  roles: string[];

  @Column({ type: 'simple-array', default: [] })
  groups: string[];

  @Column({ type: 'jsonb', default: {} })
  preferences: {
    theme: 'light' | 'dark' | 'auto';
    language: string;
    timezone: string;
    notifications: {
      email: boolean;
      push: boolean;
      mentions: boolean;
      workflowUpdates: boolean;
      documentComments: boolean;
    };
    editor: {
      autoSave: boolean;
      spellCheck: boolean;
      fontSize: number;
      fontFamily: string;
    };
  };

  @Column({ type: 'jsonb', default: {} })
  security: {
    passwordHash?: string;
    twoFactorEnabled: boolean;
    twoFactorSecret?: string;
    recoveryCodes?: string[];
    loginAttempts: number;
    lockedUntil?: Date;
    passwordChangedAt: Date;
  };

  @ManyToOne(() => Tenant, tenant => tenant.users)
  @JoinColumn({ name: 'tenantId' })
  tenant: Tenant;

  @CreateDateColumn({ type: 'timestamp' })
  createdAt: Date;

  @UpdateDateColumn({ type: 'timestamp' })
  updatedAt: Date;

  @Column({ type: 'timestamp', nullable: true })
  lastLoginAt: Date;
}