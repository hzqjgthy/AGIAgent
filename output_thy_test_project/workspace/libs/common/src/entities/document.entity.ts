import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn, ManyToOne, JoinColumn } from 'typeorm';
import { Tenant } from './tenant.entity';

/**
 * 文档实体
 * 基于Block模型的文档系统
 */
@Entity('documents')
export class Document {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'uuid' })
  tenantId: string;

  @Column({ type: 'uuid' })
  workspaceId: string;

  @Column({ type: 'uuid', nullable: true })
  parentId: string;

  @Column({ type: 'varchar', length: 500 })
  title: string;

  @Column({ type: 'varchar', length: 100, nullable: true })
  icon: string;

  @Column({ type: 'varchar', length: 500, nullable: true })
  cover: string;

  @Column({
    type: 'enum',
    enum: ['page', 'database', 'template'],
    default: 'page'
  })
  type: string;

  @Column({ type: 'uuid' })
  contentRootId: string;

  @Column({ type: 'jsonb', default: {} })
  metadata: {
    templateId?: string;
    tags: string[];
    properties: Record<string, any>;
    references: {
      documents: string[];
      databases: string[];
    };
  };

  @Column({ type: 'jsonb', default: [] })
  permissions: Array<{
    userId?: string;
    roleId?: string;
    groupId?: string;
    level: 'read' | 'comment' | 'edit' | 'admin';
    grantedBy: string;
    grantedAt: Date;
  }>;

  @Column({
    type: 'enum',
    enum: ['active', 'archived', 'deleted'],
    default: 'active'
  })
  status: string;

  @Column({ type: 'uuid' })
  createdBy: string;

  @Column({ type: 'uuid' })
  updatedBy: string;

  @ManyToOne(() => Tenant, tenant => tenant.id)
  @JoinColumn({ name: 'tenantId' })
  tenant: Tenant;

  @CreateDateColumn({ type: 'timestamp' })
  createdAt: Date;

  @UpdateDateColumn({ type: 'timestamp' })
  updatedAt: Date;

  // 版本历史存储在单独的表
  @Column({ type: 'int', default: 0 })
  version: number;
}