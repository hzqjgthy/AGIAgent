import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn, OneToMany } from 'typeorm';
import { Organization } from './organization.entity';
import { User } from './user.entity';

/**
 * 租户实体
 * 实现多租户数据隔离
 */
@Entity('tenants')
export class Tenant {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'varchar', length: 255 })
  name: string;

  @Column({ type: 'varchar', length: 100, unique: true })
  slug: string;

  @Column({
    type: 'enum',
    enum: ['free', 'pro', 'enterprise'],
    default: 'free'
  })
  plan: string;

  @Column({
    type: 'enum',
    enum: ['active', 'suspended', 'deleted'],
    default: 'active'
  })
  status: string;

  @Column({ type: 'jsonb', default: {} })
  settings: {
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
  };

  @Column({ type: 'jsonb', default: {} })
  quota: {
    maxUsers: number;
    maxStorage: number;
    maxDocuments: number;
    maxWorkflows: number;
    maxApiCallsPerMonth: number;
    currentUsage: {
      users: number;
      storage: number;
      documents: number;
      workflows: number;
      apiCalls: number;
    };
  };

  @Column({ type: 'jsonb', default: {} })
  metadata: Record<string, any>;

  @OneToMany(() => Organization, organization => organization.tenant)
  organizations: Organization[];

  @OneToMany(() => User, user => user.tenant)
  users: User[];

  @CreateDateColumn({ type: 'timestamp' })
  createdAt: Date;

  @UpdateDateColumn({ type: 'timestamp' })
  updatedAt: Date;
}