import { Injectable, Logger, OnModuleInit } from '@nestjs/common';
import { Repository, DataSource } from 'typeorm';
import { Redis } from 'ioredis';
import { InjectRepository } from '@nestjs/typeorm';
import { 
  Workflow, 
  WorkflowNode, 
  WorkflowEdge, 
  WorkflowInstance, 
  WorkflowExecution 
} from '@collabflow/shared';
import { Cron, CronExpression } from '@nestjs/schedule';

/**
 * 工作流节点类型
 */
export enum NodeType {
  START = 'start',
  END = 'end',
  TASK = 'task',
  CONDITION = 'condition',
  PARALLEL = 'parallel',
  APPROVAL = 'approval',
  WEBHOOK = 'webhook',
  DELAY = 'delay',
  EMAIL = 'email',
  SCRIPT = 'script',
  DATABASE = 'database',
}

/**
 * 工作流实例状态
 */
export enum InstanceStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  PAUSED = 'paused',
  COMPLETED = 'completed',
  FAILED = 'failed',
  CANCELLED = 'cancelled',
  WAITING_APPROVAL = 'waiting_approval',
  RETRYING = 'retrying',
}

/**
 * 节点执行结果
 */
interface NodeExecutionResult {
  success: boolean;
  output?: any;
  error?: string;
  nextNodes?: string[];
  shouldPause?: boolean;
}

/**
 * 工作流触发器
 */
export interface WorkflowTrigger {
  type: 'manual' | 'scheduled' | 'event' | 'webhook' | 'database';
  config: any;
}

/**
 * 工作流引擎
 * 实现可视化工作流引擎
 */
@Injectable()
export class WorkflowEngineService implements OnModuleInit {
  private readonly logger = new Logger(WorkflowEngineService.name);
  
  private redis: Redis;
  
  // 活跃的工作流实例
  private activeInstances = new Map<string, WorkflowInstance>();
  
  // 节点执行器映射
  private nodeExecutors = new Map<NodeType, NodeExecutor>();
  
  // 重试配置
  private readonly MAX_RETRIES = 3;
  private readonly RETRY_DELAY = 5000; // 5秒

  constructor(
    @InjectRepository(Workflow)
    private workflowRepository: Repository<Workflow>,
    @InjectRepository(WorkflowInstance)
    private instanceRepository: Repository<WorkflowInstance>,
    @InjectRepository(WorkflowExecution)
    private executionRepository: Repository<WorkflowExecution>,
    private dataSource: DataSource,
  ) {
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
  }

  async onModuleInit() {
    // 初始化节点执行器
    this.initializeNodeExecutors();
    
    // 恢复未完成的实例
    await this.recoverPendingInstances();
    
    // 启动健康检查
    this.startHealthCheck();
    
    this.logger.log('Workflow engine initialized');
  }

  /**
   * 初始化节点执行器
   */
  private initializeNodeExecutors(): void {
    this.nodeExecutors.set(NodeType.START, new StartNodeExecutor());
    this.nodeExecutors.set(NodeType.END, new EndNodeExecutor());
    this.nodeExecutors.set(NodeType.TASK, new TaskNodeExecutor());
    this.nodeExecutors.set(NodeType.CONDITION, new ConditionNodeExecutor());
    this.nodeExecutors.set(NodeType.APPROVAL, new ApprovalNodeExecutor());
    this.nodeExecutors.set(NodeType.WEBHOOK, new WebhookNodeExecutor());
    this.nodeExecutors.set(NodeType.DELAY, new DelayNodeExecutor());
    this.nodeExecutors.set(NodeType.EMAIL, new EmailNodeExecutor());
    this.nodeExecutors.set(NodeType.SCRIPT, new ScriptNodeExecutor());
    this.nodeExecutors.set(NodeType.DATABASE, new DatabaseNodeExecutor());
    this.nodeExecutors.set(NodeType.PARALLEL, new ParallelNodeExecutor());
  }

  /**
   * 启动工作流
   */
  async startWorkflow(
    workflowId: string,
    trigger: WorkflowTrigger,
    input?: any
  ): Promise<WorkflowInstance> {
    try {
      // 1. 加载工作流定义
      const workflow = await this.loadWorkflow(workflowId);
      if (!workflow) {
        throw new Error(`Workflow not found: ${workflowId}`);
      }
      
      // 2. 创建工作流实例
      const instance = await this.createInstance(workflow, trigger, input);
      
      // 3. 记录执行
      await this.recordExecution(instance.id, 'workflow_started', {
        trigger,
        input,
      });
      
      // 4. 查找起始节点
      const startNode = this.findStartNode(workflow.nodes);
      if (!startNode) {
        throw new Error('Start node not found');
      }
      
      // 5. 开始执行
      await this.executeNode(instance, startNode.id);
      
      this.logger.log(`Workflow started: ${instance.id}`);
      
      return instance;
      
    } catch (error) {
      this.logger.error('Failed to start workflow', error);
      throw error;
    }
  }

  /**
   * 执行节点
   */
  async executeNode(
    instance: WorkflowInstance,
    nodeId: string,
    input?: any
  ): Promise<NodeExecutionResult> {
    try {
      // 1. 获取节点定义
      const node = this.findNode(instance.workflow, nodeId);
      if (!node) {
        throw new Error(`Node not found: ${nodeId}`);
      }
      
      // 2. 更新实例状态
      await this.updateInstanceStatus(instance, InstanceStatus.RUNNING);
      
      // 3. 记录执行开始
      await this.recordExecution(instance.id, 'node_started', {
        nodeId,
        nodeType: node.type,
        input,
      });
      
      // 4. 获取节点执行器
      const executor = this.nodeExecutors.get(node.type as NodeType);
      if (!executor) {
        throw new Error(`No executor for node type: ${node.type}`);
      }
      
      // 5. 执行节点
      const result = await executor.execute({
        node,
        instance,
        input,
        context: instance.context,
        services: {
          redis: this.redis,
          dataSource: this.dataSource,
          logger: this.logger,
        },
      });
      
      // 6. 更新上下文
      if (result.output !== undefined) {
        instance.context[nodeId] = result.output;
      }
      
      // 7. 记录执行结果
      await this.recordExecution(instance.id, 'node_completed', {
        nodeId,
        result,
      });
      
      // 8. 处理后续节点
      if (result.shouldPause) {
        await this.updateInstanceStatus(instance, InstanceStatus.PAUSED);
        return result;
      }
      
      if (result.nextNodes) {
        // 并行执行多个节点
        await Promise.all(
          result.nextNodes.map(nextNodeId => 
            this.executeNode(instance, nextNodeId, result.output)
          )
        );
      } else {
        // 顺序执行下一个节点
        const nextNodeId = this.findNextNode(instance.workflow, nodeId, result.output);
        if (nextNodeId) {
          await this.executeNode(instance, nextNodeId, result.output);
        } else {
          // 工作流结束
          await this.completeInstance(instance);
        }
      }
      
      return result;
      
    } catch (error) {
      this.logger.error(`Failed to execute node: ${nodeId}`, error);
      
      // 记录错误
      await this.recordExecution(instance.id, 'node_failed', {
        nodeId,
        error: error.message,
      });
      
      // 执行补偿事务
      await this.executeCompensation(instance, nodeId);
      
      // 重试或失败
      return await this.handleNodeFailure(instance, nodeId, error);
    }
  }

  /**
   * 处理节点失败
   */
  private async handleNodeFailure(
    instance: WorkflowInstance,
    nodeId: string,
    error: Error
  ): Promise<NodeExecutionResult> {
    // 检查重试次数
    const retryCount = instance.retryCount[nodeId] || 0;
    
    if (retryCount < this.MAX_RETRIES) {
      // 增加重试计数
      instance.retryCount[nodeId] = retryCount + 1;
      
      // 延迟重试
      await this.updateInstanceStatus(instance, InstanceStatus.RETRYING);
      
      setTimeout(async () => {
        await this.executeNode(instance, nodeId);
      }, this.RETRY_DELAY * (retryCount + 1)); // 指数退避
      
      return {
        success: false,
        error: error.message,
      };
    } else {
      // 重试次数用尽，标记实例为失败
      await this.updateInstanceStatus(instance, InstanceStatus.FAILED);
      
      return {
        success: false,
        error: error.message,
      };
    }
  }

  /**
   * 执行补偿事务
   */
  private async executeCompensation(
    instance: WorkflowInstance,
    failedNodeId: string
  ): Promise<void> {
    this.logger.log(`Executing compensation for node: ${failedNodeId}`);
    
    // 获取已执行的节点
    const executedNodes = Object.keys(instance.context);
    
    // 反向执行补偿
    for (let i = executedNodes.length - 1; i >= 0; i--) {
      const nodeId = executedNodes[i];
      
      if (nodeId === failedNodeId) break;
      
      const node = this.findNode(instance.workflow, nodeId);
      if (!node || !node.compensation) continue;
      
      try {
        // 执行补偿逻辑
        await this.executeCompensationNode(instance, node);
        
        this.logger.log(`Compensation executed for node: ${nodeId}`);
      } catch (error) {
        this.logger.error(`Compensation failed for node: ${nodeId}`, error);
      }
    }
  }

  /**
   * 执行补偿节点
   */
  private async executeCompensationNode(
    instance: WorkflowInstance,
    node: WorkflowNode
  ): Promise<void> {
    const compensation = node.compensation;
    
    // 根据补偿类型执行
    switch (compensation.type) {
      case 'webhook':
        // 调用补偿webhook
        break;
      
      case 'script':
        // 执行补偿脚本
        break;
      
      case 'custom':
        // 执行自定义补偿逻辑
        break;
    }
  }

  /**
   * 批准审批
   */
  async approveApproval(instanceId: string, nodeId: string, userId: string): Promise<void> {
    const instance = await this.getInstance(instanceId);
    if (!instance) {
      throw new Error(`Instance not found: ${instanceId}`);
    }
    
    const node = this.findNode(instance.workflow, nodeId);
    if (!node || node.type !== NodeType.APPROVAL) {
      throw new Error(`Approval node not found: ${nodeId}`);
    }
    
    // 记录批准
    await this.recordExecution(instanceId, 'approval_approved', {
      nodeId,
      userId,
    });
    
    // 继续执行
    await this.executeNode(instance, nodeId, { approved: true, approvedBy: userId });
  }

  /**
   * 拒绝审批
   */
  async rejectApproval(
    instanceId: string,
    nodeId: string,
    userId: string,
    reason: string
  ): Promise<void> {
    const instance = await this.getInstance(instanceId);
    if (!instance) {
      throw new Error(`Instance not found: ${instanceId}`);
    }
    
    const node = this.findNode(instance.workflow, nodeId);
    if (!node || node.type !== NodeType.APPROVAL) {
      throw new Error(`Approval node not found: ${nodeId}`);
    }
    
    // 记录拒绝
    await this.recordExecution(instanceId, 'approval_rejected', {
      nodeId,
      userId,
      reason,
    });
    
    // 执行补偿
    await this.executeCompensation(instance, nodeId);
    
    // 标记为失败
    await this.updateInstanceStatus(instance, InstanceStatus.FAILED);
  }

  /**
   * 暂停工作流
   */
  async pauseWorkflow(instanceId: string): Promise<void> {
    const instance = await this.getInstance(instanceId);
    if (!instance) return;
    
    await this.updateInstanceStatus(instance, InstanceStatus.PAUSED);
    
    this.logger.log(`Workflow paused: ${instanceId}`);
  }

  /**
   * 恢复工作流
   */
  async resumeWorkflow(instanceId: string): Promise<void> {
    const instance = await this.getInstance(instanceId);
    if (!instance || instance.status !== InstanceStatus.PAUSED) return;
    
    // 获取当前节点
    const currentNodeId = instance.currentNode;
    if (currentNodeId) {
      await this.executeNode(instance, currentNodeId);
    }
    
    this.logger.log(`Workflow resumed: ${instanceId}`);
  }

  /**
   * 取消工作流
   */
  async cancelWorkflow(instanceId: string): Promise<void> {
    const instance = await this.getInstance(instanceId);
    if (!instance) return;
    
    await this.updateInstanceStatus(instance, InstanceStatus.CANCELLED);
    
    // 执行补偿
    await this.executeCompensation(instance, instance.currentNode);
    
    this.logger.log(`Workflow cancelled: ${instanceId}`);
  }

  /**
   * 完成实例
   */
  private async completeInstance(instance: WorkflowInstance): Promise<void> {
    await this.updateInstanceStatus(instance, InstanceStatus.COMPLETED);
    
    await this.recordExecution(instance.id, 'workflow_completed', {
      context: instance.context,
    });
    
    this.logger.log(`Workflow completed: ${instance.id}`);
  }

  /**
   * 创建实例
   */
  private async createInstance(
    workflow: Workflow,
    trigger: WorkflowTrigger,
    input?: any
  ): Promise<WorkflowInstance> {
    const instance = this.instanceRepository.create({
      id: this.generateInstanceId(),
      workflowId: workflow.id,
      workflow,
      status: InstanceStatus.RUNNING,
      trigger,
      context: input || {},
      retryCount: {},
      createdAt: new Date(),
      updatedAt: new Date(),
    });
    
    await this.instanceRepository.save(instance);
    this.activeInstances.set(instance.id, instance);
    
    return instance;
  }

  /**
   * 更新实例状态
   */
  private async updateInstanceStatus(
    instance: WorkflowInstance,
    status: InstanceStatus
  ): Promise<void> {
    instance.status = status;
    instance.updatedAt = new Date();
    
    await this.instanceRepository.save(instance);
    
    // 发送事件
    await this.redis.publish(
      `workflow:instance:${instance.id}`,
      JSON.stringify({ status })
    );
  }

  /**
   * 记录执行
   */
  private async recordExecution(
    instanceId: string,
    event: string,
    data: any
  ): Promise<void> {
    const execution = this.executionRepository.create({
      id: this.generateExecutionId(),
      instanceId,
      event,
      data,
      timestamp: new Date(),
    });
    
    await this.executionRepository.save(execution);
  }

  /**
   * 加载工作流
   */
  private async loadWorkflow(workflowId: string): Promise<Workflow | null> {
    return this.workflowRepository.findOne({
      where: { id: workflowId },
      relations: ['nodes', 'edges'],
    });
  }

  /**
   * 查找节点
   */
  private findNode(workflow: Workflow, nodeId: string): WorkflowNode | undefined {
    return workflow.nodes.find(n => n.id === nodeId);
  }

  /**
   * 查找起始节点
   */
  private findStartNode(nodes: WorkflowNode[]): WorkflowNode | undefined {
    return nodes.find(n => n.type === NodeType.START);
  }

  /**
   * 查找下一个节点
   */
  private findNextNode(
    workflow: Workflow,
    currentNodeId: string,
    output?: any
  ): string | null {
    // 查找从当前节点出发的边
    const edges = workflow.edges.filter(e => e.source === currentNodeId);
    
    if (edges.length === 0) {
      return null;
    }
    
    if (edges.length === 1) {
      return edges[0].target;
    }
    
    // 多条边，检查条件
    for (const edge of edges) {
      if (!edge.condition || this.evaluateCondition(edge.condition, output)) {
        return edge.target;
      }
    }
    
    return null;
  }

  /**
   * 评估条件
   */
  private evaluateCondition(condition: any, context: any): boolean {
    // 简化实现
    // 实际应该使用表达式引擎
    try {
      // eslint-disable-next-line no-new-func
      const fn = new Function('context', `return ${condition.expression}`);
      return fn(context);
    } catch {
      return false;
    }
  }

  /**
   * 获取实例
   */
  private async getInstance(instanceId: string): Promise<WorkflowInstance | null> {
    // 先从内存查找
    let instance = this.activeInstances.get(instanceId);
    
    if (!instance) {
      // 从数据库加载
      instance = await this.instanceRepository.findOne({
        where: { id: instanceId },
        relations: ['workflow'],
      });
      
      if (instance) {
        this.activeInstances.set(instanceId, instance);
      }
    }
    
    return instance;
  }

  /**
   * 恢复未完成的实例
   */
  @Cron(CronExpression.EVERY_MINUTE)
  private async recoverPendingInstances(): Promise<void> {
    const pendingInstances = await this.instanceRepository.find({
      where: [
        { status: InstanceStatus.RUNNING },
        { status: InstanceStatus.RETRYING },
      ],
      relations: ['workflow'],
    });
    
    for (const instance of pendingInstances) {
      const age = Date.now() - instance.updatedAt.getTime();
      
      // 如果超过5分钟未更新，可能已经崩溃
      if (age > 5 * 60 * 1000) {
        this.logger.warn(`Recovering stale instance: ${instance.id}`);
        
        // 重新执行当前节点
        if (instance.currentNode) {
          await this.executeNode(instance, instance.currentNode);
        }
      }
    }
  }

  /**
   * 启动健康检查
   */
  private startHealthCheck(): void {
    setInterval(() => {
      this.checkHealth();
    }, 60000); // 每分钟
  }

  /**
   * 健康检查
   */
  private checkHealth(): void {
    this.logger.log(`Active instances: ${this.activeInstances.size}`);
    
    // 检查Redis连接
    this.redis.ping().catch(error => {
      this.logger.error('Redis health check failed', error);
    });
  }

  /**
   * 生成实例ID
   */
  private generateInstanceId(): string {
    return `wf_inst_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 生成执行ID
   */
  private generateExecutionId(): string {
    return `wf_exec_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
}

/**
 * 节点执行器接口
 */
interface NodeExecutor {
  execute(params: {
    node: WorkflowNode;
    instance: WorkflowInstance;
    input?: any;
    context: any;
    services: any;
  }): Promise<NodeExecutionResult>;
}

/**
 * 起始节点执行器
 */
class StartNodeExecutor implements NodeExecutor {
  async execute(): Promise<NodeExecutionResult> {
    return {
      success: true,
    };
  }
}

/**
 * 结束节点执行器
 */
class EndNodeExecutor implements NodeExecutor {
  async execute(): Promise<NodeExecutionResult> {
    return {
      success: true,
    };
  }
}

/**
 * 任务节点执行器
 */
class TaskNodeExecutor implements NodeExecutor {
  async execute({ node, input }: any): Promise<NodeExecutionResult> {
    // 执行任务
    const taskResult = await this.executeTask(node.config, input);
    
    return {
      success: true,
      output: taskResult,
    };
  }

  private async executeTask(config: any, input: any): Promise<any> {
    // 根据任务类型执行
    switch (config.type) {
      case 'http':
        return this.executeHttpTask(config, input);
      case 'script':
        return this.executeScriptTask(config, input);
      default:
        return input;
    }
  }

  private async executeHttpTask(config: any, input: any): Promise<any> {
    // HTTP请求
    return fetch(config.url, {
      method: config.method || 'POST',
      headers: config.headers,
      body: JSON.stringify(input),
    }).then(res => res.json());
  }

  private async executeScriptTask(config: any, input: any): Promise<any> {
    // 执行脚本
    // eslint-disable-next-line no-new-func
    const fn = new Function('input', config.script);
    return fn(input);
  }
}

/**
 * 条件节点执行器
 */
class ConditionNodeExecutor implements NodeExecutor {
  async execute({ node, input }: any): Promise<NodeExecutionResult> {
    // 评估条件
    const result = this.evaluateCondition(node.config, input);
    
    return {
      success: true,
      output: { conditionResult: result },
      nextNodes: result ? [node.config.trueNode] : [node.config.falseNode],
    };
  }

  private evaluateCondition(config: any, input: any): boolean {
    // eslint-disable-next-line no-new-func
    const fn = new Function('input', `return ${config.expression}`);
    return fn(input);
  }
}

/**
 * 审批节点执行器
 */
class ApprovalNodeExecutor implements NodeExecutor {
  async execute({ node, instance }: any): Promise<NodeExecutionResult> {
    // 等待人工审批
    return {
      success: true,
      shouldPause: true,
    };
  }
}

/**
 * Webhook节点执行器
 */
class WebhookNodeExecutor implements NodeExecutor {
  async execute({ node, input }: any): Promise<NodeExecutionResult> {
    const response = await fetch(node.config.url, {
      method: node.config.method || 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...node.config.headers,
      },
      body: JSON.stringify(input),
    });
    
    const result = await response.json();
    
    return {
      success: response.ok,
      output: result,
    };
  }
}

/**
 * 延迟节点执行器
 */
class DelayNodeExecutor implements NodeExecutor {
  async execute({ node }: any): Promise<NodeExecutionResult> {
    await new Promise(resolve => 
      setTimeout(resolve, node.config.duration || 1000)
    );
    
    return {
      success: true,
    };
  }
}

/**
 * 邮件节点执行器
 */
class EmailNodeExecutor implements NodeExecutor {
  async execute({ node, input }: any): Promise<NodeExecutionResult> {
    // 发送邮件
    // 简化实现
    console.log(`Sending email to ${node.config.to}`);
    
    return {
      success: true,
    };
  }
}

/**
 * 脚本节点执行器
 */
class ScriptNodeExecutor implements NodeExecutor {
  async execute({ node, input }: any): Promise<NodeExecutionResult> {
    try {
      // eslint-disable-next-line no-new-func
      const fn = new Function('input', 'context', node.config.script);
      const result = fn(input, {});
      
      return {
        success: true,
        output: result,
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
      };
    }
  }
}

/**
 * 数据库节点执行器
 */
class DatabaseNodeExecutor implements NodeExecutor {
  async execute({ node, services, input }: any): Promise<NodeExecutionResult> {
    const { dataSource } = services;
    
    try {
      const result = await dataSource.query(node.config.query, input);
      
      return {
        success: true,
        output: result,
      };
    } catch (error) {
      return {
        success: false,
        error: error.message,
      };
    }
  }
}

/**
 * 并行节点执行器
 */
class ParallelNodeExecutor implements NodeExecutor {
  async execute({ node, instance, input }: any): Promise<NodeExecutionResult> {
    // 返回所有并行节点
    return {
      success: true,
      output: input,
      nextNodes: node.config.parallelNodes,
    };
  }
}