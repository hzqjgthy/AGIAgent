import {
  Entity,
  PrimaryColumn,
  Column,
  CreateDateColumn,
  UpdateDateColumn,
  OneToMany,
  Index,
  ManyToOne,
  JoinColumn,
} from 'typeorm';

/**
 * 工作流状态枚举
 */
export enum WorkflowStatus {
  DRAFT = 'draft',
  ACTIVE = 'active',
  PAUSED = 'paused',
  ARCHIVED = 'archived',
}

/**
 * 工作流实体
 */
@Entity('workflows')
@Index(['tenantId', 'deletedAt'])
export class Workflow {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column()
  name: string;

  @Column({ type: 'text', nullable: true })
  description: string;

  @Column({
    type: 'enum',
    enum: WorkflowStatus,
    default: WorkflowStatus.DRAFT,
  })
  status: WorkflowStatus;

  @Column({ type: 'json' })
  trigger: {
    type: 'manual' | 'scheduled' | 'event' | 'webhook' | 'database';
    config: {
      // 手动触发
      manual?: {
        allowedRoles: string[];
      };
      // 定时触发
      schedule?: {
        cron: string;
        timezone: string;
      };
      // 事件触发
      event?: {
        eventType: string;
        filters: Record<string, any>;
      };
      // Webhook 触发
      webhook?: {
        path: string;
        authentication: 'none' | 'api_key' | 'oauth';
      };
      // 数据库触发
      database?: {
        databaseId: string;
        operation: 'create' | 'update' | 'delete';
        filters: Record<string, any>;
      };
    };
  };

  @Column({ type: 'json' })
  variables: Array<{
    name: string;
    type: 'string' | 'number' | 'boolean' | 'object' | 'array';
    defaultValue?: any;
    required: boolean;
  }>;

  @Column({ type: 'json' })
  settings: {
    timeout: number; // 秒
    retryPolicy: {
      maxRetries: number;
      backoffMultiplier: number;
      initialDelay: number;
    };
    errorHandling: 'stop' | 'continue' | 'retry';
    compensationEnabled: boolean;
  };

  @Column({ name: 'version', default: 1 })
  version: number;

  @Column({ name: 'created_by_id' })
  createdById: string;

  @Column({ name: 'updated_by_id', nullable: true })
  updatedById: string;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @OneToMany(() => WorkflowNode, node => node.workflow)
  nodes: WorkflowNode[];

  @OneToMany(() => WorkflowEdge, edge => edge.workflow)
  edges: WorkflowEdge[];

  @OneToMany(() => WorkflowInstance, instance => instance.workflow)
  instances: WorkflowInstance[];

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 工作流节点实体
 */
@Entity('workflow_nodes')
@Index(['workflowId', 'deletedAt'])
export class WorkflowNode {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'workflow_id' })
  workflowId: string;

  @Column()
  name: string;

  @Column()
  type: string; // start, end, task, condition, approval, webhook, delay, etc.

  @Column({ type: 'json' })
  config: {
    // 任务配置
    task?: {
      type: 'http' | 'script' | 'database' | 'email' | 'custom';
      config: Record<string, any>;
    };
    // 条件配置
    condition?: {
      expression: string;
      trueNode: string;
      falseNode: string;
    };
    // 审批配置
    approval?: {
      assignees: string[];
      approvers: Array<{
        userId?: string;
        roleId?: string;
        order: number;
      }>;
      minApprovals: number;
      timeout: number;
    };
    // HTTP 请求配置
    http?: {
      url: string;
      method: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';
      headers: Record<string, string>;
      body: any;
      authentication: 'none' | 'basic' | 'bearer' | 'api_key';
    };
    // 延迟配置
    delay?: {
      duration: number;
      unit: 'seconds' | 'minutes' | 'hours' | 'days';
    };
    // 其他配置
    [key: string]: any;
  };

  @Column({ name: 'retry_config', type: 'json', nullable: true })
  retryConfig: {
    maxRetries: number;
    backoffMultiplier: number;
    initialDelay: number;
  };

  @Column({ name: 'compensation', type: 'json', nullable: true })
  compensation: {
    type: 'webhook' | 'script' | 'custom';
    config: Record<string, any>;
  };

  @Column()
  position: {
    x: number;
    y: number;
  };

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 工作流边实体
 */
@Entity('workflow_edges')
@Index(['workflowId', 'deletedAt'])
export class WorkflowEdge {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'workflow_id' })
  workflowId: string;

  @Column({ name: 'source_id' })
  sourceId: string;

  @Column({ name: 'target_id' })
  targetId: string;

  @Column({ type: 'json', nullable: true })
  condition: {
    expression: string;
    operator: 'eq' | 'ne' | 'gt' | 'lt' | 'gte' | 'lte' | 'contains' | 'and' | 'or';
    value: any;
  };

  @Column({ name: 'label', nullable: true })
  label: string;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 工作流实例实体
 */
@Entity('workflow_instances')
@Index(['workflowId', 'status'])
@Index(['tenantId', 'status'])
export class WorkflowInstance {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'workflow_id' })
  workflowId: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'triggered_by_id', nullable: true })
  triggeredById: string;

  @Column({
    type: 'enum',
    enum: ['pending', 'running', 'paused', 'completed', 'failed', 'cancelled', 'waiting_approval', 'retrying'],
    default: 'pending',
  })
  status: string;

  @Column({ type: 'json' })
  trigger: {
    type: string;
    data: any;
  };

  @Column({ type: 'json' })
  input: Record<string, any>;

  @Column({ type: 'json' })
  output: Record<string, any>;

  @Column({ type: 'json' })
  context: Record<string, any>;

  @Column({ name: 'current_node', nullable: true })
  currentNode: string;

  @Column({ type: 'json' })
  retryCount: Record<string, number>;

  @Column({ name: 'started_at', nullable: true })
  startedAt: Date;

  @Column({ name: 'completed_at', nullable: true })
  completedAt: Date;

  @Column({ name: 'error_message', nullable: true })
  errorMessage: string;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @ManyToOne(() => Workflow, workflow => workflow.instances)
  @JoinColumn({ name: 'workflow_id' })
  workflow: Workflow;

  @OneToMany(() => WorkflowExecution, execution => execution.instance)
  executions: WorkflowExecution[];

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 工作流执行记录实体
 */
@Entity('workflow_executions')
@Index(['instanceId', 'timestamp'])
export class WorkflowExecution {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'instance_id' })
  instanceId: string;

  @Column()
  event: string; // workflow_started, node_started, node_completed, node_failed, etc.

  @Column({ type: 'json' })
  data: {
    nodeId?: string;
    nodeType?: string;
    input?: any;
    output?: any;
    error?: string;
    [key: string]: any;
  };

  @Column()
  timestamp: Date;

  @ManyToOne(() => WorkflowInstance, instance => instance.executions)
  @JoinColumn({ name: 'instance_id' })
  instance: WorkflowInstance;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}