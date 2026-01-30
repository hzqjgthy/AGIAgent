import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn } from 'typeorm';

/**
 * 工作流定义实体
 * 支持可视化流程设计和多种触发器
 */
@Entity('workflow_definitions')
export class WorkflowDefinition {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'uuid' })
  tenantId: string;

  @Column({ type: 'varchar', length: 255 })
  name: string;

  @Column({ type: 'text', nullable: true })
  description: string;

  @Column({ type: 'int', default: 1 })
  version: number;

  @Column({
    type: 'enum',
    enum: ['draft', 'active', 'archived'],
    default: 'draft'
  })
  status: string;

  @Column({ type: 'jsonb', default: {} })
  trigger: {
    type: 'webhook' | 'schedule' | 'document' | 'manual' | 'event';
    config: {
      webhook?: {
        path: string;
        method: 'GET' | 'POST' | 'PUT' | 'DELETE';
        headers?: Record<string, string>;
      };
      schedule?: {
        cron: string;
        timezone: string;
      };
      document?: {
        databaseId: string;
        condition: {
          propertyId: string;
          operator: string;
          value: any;
        };
      };
      event?: {
        eventType: string;
        source: string;
      };
    };
  };

  @Column({ type: 'jsonb', default: [] })
  nodes: Array<{
    id: string;
    type: 'start' | 'end' | 'action' | 'condition' | 'approval' | 
          'delay' | 'parallel' | 'merge' | 'apiCall' | 'script' | 
          'notification' | 'transform';
    position: { x: number; y: number };
    config: any;
    retryPolicy?: {
      maxAttempts: number;
      backoffStrategy: 'fixed' | 'exponential' | 'linear';
      initialDelay: number;
      maxDelay: number;
    };
    timeout?: number;
  }>;

  @Column({ type: 'jsonb', default: [] })
  connections: Array<{
    id: string;
    sourceNodeId: string;
    targetNodeId: string;
    sourceHandle?: string;
    targetHandle?: string;
    condition?: string;
  }>;

  @Column({ type: 'jsonb', default: [] })
  variables: Array<{
    id: string;
    name: string;
    type: 'string' | 'number' | 'boolean' | 'object' | 'array';
    defaultValue?: any;
    description?: string;
  }>;

  @Column({ type: 'jsonb', default: {} })
  settings: {
    idempotencyKey?: string;
    compensationEnabled: boolean;
    timeout: number;
    errorHandling: 'stop' | 'continue' | 'retry';
  };

  @Column({ type: 'jsonb', default: [] })
  permissions: Array<{
    userId?: string;
    roleId?: string;
    level: 'view' | 'execute' | 'edit' | 'admin';
  }>;

  @Column({ type: 'uuid' })
  createdBy: string;

  @CreateDateColumn({ type: 'timestamp' })
  createdAt: Date;

  @UpdateDateColumn({ type: 'timestamp' })
  updatedAt: Date;
}

/**
 * 工作流实例实体
 * 记录工作流执行状态
 */
@Entity('workflow_instances')
export class WorkflowInstance {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'uuid' })
  workflowId: string;

  @Column({ type: 'uuid' })
  tenantId: string;

  @Column({ type: 'int' })
  workflowVersion: number;

  @Column({
    type: 'enum',
    enum: ['pending', 'running', 'waiting', 'completed', 'failed', 'cancelled', 'compensating'],
    default: 'pending'
  })
  status: string;

  @Column({ type: 'jsonb', default: {} })
  triggerData: any;

  @Column({ type: 'varchar', length: 100, nullable: true })
  currentNodeId: string;

  @Column({ type: 'jsonb', default: [] })
  executionHistory: Array<{
    stepId: string;
    nodeId: string;
    status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped';
    input: any;
    output?: any;
    error?: string;
    startedAt: Date;
    completedAt?: Date;
    duration?: number;
  }>;

  @Column({ type: 'jsonb', default: {} })
  variables: Record<string, any>;

  @Column({ type: 'jsonb', nullable: true })
  error: {
    code: string;
    message: string;
    details?: any;
    nodeId: string;
    occurredAt: Date;
  };

  @CreateDateColumn({ type: 'timestamp' })
  startedAt: Date;

  @Column({ type: 'timestamp', nullable: true })
  completedAt: Date;

  @Column({ type: 'int', nullable: true })
  duration: number;

  @Column({ type: 'int', default: 0 })
  retryCount: number;
}

/**
 * 补偿事务记录实体
 */
@Entity('compensation_records')
export class CompensationRecord {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'uuid' })
  instanceId: string;

  @Column({ type: 'varchar', length: 100 })
  stepId: string;

  @Column({ type: 'varchar', length: 100 })
  nodeId: string;

  @Column({ type: 'varchar', length: 100 })
  compensationNodeId: string;

  @Column({
    type: 'enum',
    enum: ['pending', 'completed', 'failed'],
    default: 'pending'
  })
  status: string;

  @Column({ type: 'jsonb', default: {} })
  originalData: any;

  @Column({ type: 'jsonb', nullable: true })
  compensatingData: any;

  @Column({ type: 'timestamp', nullable: true })
  executedAt: Date;

  @CreateDateColumn({ type: 'timestamp' })
  createdAt: Date;
}