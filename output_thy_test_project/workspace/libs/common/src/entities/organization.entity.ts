import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn, ManyToOne, JoinColumn, ManyToMany } from 'typeorm';
import { Tenant } from './tenant.entity';

/**
 * 组织实体
 * 支持多层级组织结构（公司-部门-项目）
 */
@Entity('organizations')
export class Organization {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'uuid' })
  tenantId: string;

  @Column({ type: 'varchar', length: 255 })
  name: string;

  @Column({
    type: 'enum',
    enum: ['company', 'department', 'project'],
    default: 'department'
  })
  type: string;

  @Column({ type: 'uuid', nullable: true })
  parentId: string;

  @Column({ type: 'varchar', length: 1000 })
  path: string;

  @Column({ type: 'uuid' })
  owner: string;

  @Column({ type: 'jsonb', default: [] })
  members: Array<{
    userId: string;
    role: 'owner' | 'admin' | 'member' | 'guest';
    permissions: string[];
    joinedAt: Date;
  }>;

  @Column({ type: 'jsonb', default: {} })
  settings: {
    defaultPermissions: string[];
    inheritPermissions: boolean;
    memberVisibility: 'all' | 'admins' | 'owners';
  };

  @Column({ type: 'jsonb', default: [] })
  permissions: Array<{
    id: string;
    resource: string;
    action: string;
    scope: any;
  }>;

  @ManyToOne(() => Tenant, tenant => tenant.organizations)
  @JoinColumn({ name: 'tenantId' })
  tenant: Tenant;

  @CreateDateColumn({ type: 'timestamp' })
  createdAt: Date;

  @UpdateDateColumn({ type: 'timestamp' })
  updatedAt: Date;
}