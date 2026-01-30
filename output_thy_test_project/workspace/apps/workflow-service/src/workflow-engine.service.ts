import { Injectable, Logger } from '@nestjs/common';
import { Cron, CronExpression, Interval } from '@nestjs/schedule';
import { Redis } from 'ioredis';
import { v4 as uuidv4 } from 'uuid';
import { EventEmitter2 } from '@nestjs/event-emitter';

/**
 * 工作流执行上下文
 */
export interface ExecutionContext {
  instanceId: string;
  workflowId: string;
  tenantId: string;
  variables: Map<string, any>;
  currentStep: string;
  status: 'pending' | 'running' | 'waiting' | 'completed' | 'failed' | 'cancelled' | 'compensating';
  history: ExecutionHistory[];
  error?: ErrorInfo;
  retryCount: number;
  startedAt: Date;
  completedAt?: Date;
}

export interface ExecutionHistory {
  stepId: string;
  nodeId: string;
  status: 'running' | 'completed' | 'failed' | 'skipped';
  input: any;
  output?: any;
  error?: string;
  startedAt: Date;
  completedAt?: Date;
  duration?: number;
}

export interface ErrorInfo {
  code: string;
  message: string;
  details?: any;
  nodeId: string;
  occurredAt: Date;
}

/**
 * 工作流节点执行器
 */
export interface NodeExecutor {
  execute(context: ExecutionContext, config: any): Promise<ExecutionResult>;
  compensate?(context: ExecutionContext, config: any): Promise<void>;
}

export interface ExecutionResult {
  success: boolean;
  output?: any;
  error?: string;
  nextNodeId?: string;
  shouldWait?: boolean;
}

/**
 * 工作流引擎服务
 */
@Injectable()
export class WorkflowEngineService {
  private readonly logger = new Logger(WorkflowEngineService.name);
  
  // 执行中的实例
  private runningInstances = new Map<string, ExecutionContext>();
  
  // 等待中的实例（等待审批、定时等）
  private waitingInstances = new Map<string, ExecutionContext>();
  
  // 节点执行器注册表
  private executors = new Map<string, NodeExecutor>();
  
  // 补偿事务栈
  private compensationStacks = new Map<string, string[]>();
  
  private redis: Redis;
  private eventEmitter: EventEmitter2;

  constructor(eventEmitter: EventEmitter2) {
    this.eventEmitter = eventEmitter;
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
    
    this.registerExecutors();
    this.setupRedisSubscriptions();
  }

  /**
   * 注册节点执行器
   */
  private registerExecutors(): void {
    // API调用执行器
    this.registerExecutor('apiCall', {
      execute: async (context, config) => {
        const { method, url, headers, body, timeout } = config;
        
        try {
          const response = await fetch(url, {
            method,
            headers: headers || {},
            body: body ? JSON.stringify(body) : undefined,
            signal: AbortSignal.timeout(timeout || 30000),
          });
          
          const data = await response.json();
          
          return {
            success: response.ok,
            output: data,
            error: response.ok ? undefined : `API call failed: ${response.statusText}`,
          };
        } catch (error) {
          return {
            success: false,
            error: error.message,
          };
        }
      },
    });
    
    // 脚本执行器
    this.registerExecutor('script', {
      execute: async (context, config) => {
        const { script, language } = config;
        
        try {
          // 安全的脚本执行（使用沙箱）
          const result = await this.executeScriptSafely(script, language, context.variables);
          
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
      },
    });
    
    // 条件分支执行器
    this.registerExecutor('condition', {
      execute: async (context, config) => {
        const { expression } = config;
        
        try {
          const result = this.evaluateExpression(expression, context.variables);
          
          return {
            success: true,
            output: result,
            nextNodeId: result ? config.trueNodeId : config.falseNodeId,
          };
        } catch (error) {
          return {
            success: false,
            error: error.message,
          };
        }
      },
    });
    
    // 审批执行器
    this.registerExecutor('approval', {
      execute: async (context, config) => {
        const { approvers, timeout } = config;
        
        // 将实例移动到等待队列
        context.status = 'waiting';
        this.waitingInstances.set(context.instanceId, context);
        this.runningInstances.delete(context.instanceId);
        
        // 发送审批请求
        await this.sendApprovalRequest(context, approvers);
        
        // 设置超时
        if (timeout) {
          setTimeout(() => {
            this.handleApprovalTimeout(context.instanceId);
          }, timeout);
        }
        
        return {
          success: true,
          shouldWait: true,
        };
      },
    });
    
    // 延迟执行器
    this.registerExecutor('delay', {
      execute: async (context, config) => {
        const { duration } = config;
        
        return new Promise((resolve) => {
          setTimeout(() => {
            resolve({
              success: true,
            });
          }, duration);
        });
      },
    });
    
    // 并行执行器
    this.registerExecutor('parallel', {
      execute: async (context, config) => {
        const { branches } = config;
        
        const results = await Promise.allSettled(
          branches.map((branch: any) => this.executeBranch(context, branch))
        );
        
        const success = results.every(r => r.status === 'fulfilled');
        
        return {
          success,
          output: results.map(r => r.status === 'fulfilled' ? r.value : r.reason),
        };
      },
    });
    
    // 数据转换执行器
    this.registerExecutor('transform', {
      execute: async (context, config) => {
        const { transformation } = config;
        
        try {
          const result = this.applyTransformation(context.variables, transformation);
          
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
      },
    });
    
    // 通知执行器
    this.registerExecutor('notification', {
      execute: async (context, config) => {
        const { channels, template, data } = config;
        
        await this.sendNotification(channels, template, {
          ...context.variables,
          ...data,
        });
        
        return {
          success: true,
        };
      },
    });
  }

  /**
   * 启动工作流实例
   */
  async startInstance(
    workflowId: string,
    tenantId: string,
    triggerData: any,
    initialVariables?: Record<string, any>
  ): Promise<string> {
    const instanceId = uuidv4();
    
    const context: ExecutionContext = {
      instanceId,
      workflowId,
      tenantId,
      variables: new Map(Object.entries(initialVariables || {})),
      currentStep: 'start',
      status: 'running',
      history: [],
      retryCount: 0,
      startedAt: new Date(),
    };
    
    // 保存到数据库
    await this.saveInstance(context);
    
    // 添加到运行队列
    this.runningInstances.set(instanceId, context);
    
    // 初始化补偿栈
    this.compensationStacks.set(instanceId, []);
    
    // 发出事件
    this.eventEmitter.emit('workflow.started', context);
    
    // 开始执行
    this.executeNextStep(context).catch(error => {
      this.logger.error(`Failed to start instance ${instanceId}`, error);
      this.handleInstanceError(context, error);
    });
    
    return instanceId;
  }

  /**
   * 执行下一步
   */
  private async executeNextStep(context: ExecutionContext): Promise<void> {
    if (context.status !== 'running') {
      return;
    }
    
    // 获取工作流定义
    const workflow = await this.getWorkflowDefinition(context.workflowId);
    if (!workflow) {
      throw new Error('Workflow definition not found');
    }
    
    // 查找下一个节点
    const currentNode = workflow.nodes.find(n => n.id === context.currentStep);
    if (!currentNode) {
      await this.completeInstance(context);
      return;
    }
    
    // 执行节点
    const executor = this.executors.get(currentNode.type);
    if (!executor) {
      throw new Error(`No executor found for node type: ${currentNode.type}`);
    }
    
    // 记录开始
    const historyEntry: ExecutionHistory = {
      stepId: uuidv4(),
      nodeId: currentNode.id,
      status: 'running',
      input: this.serializeVariables(context.variables),
      startedAt: new Date(),
    };
    context.history.push(historyEntry);
    
    try {
      // 执行节点
      const result = await executor.execute(context, currentNode.config);
      
      // 更新历史记录
      historyEntry.status = result.success ? 'completed' : 'failed';
      historyEntry.output = result.output;
      historyEntry.error = result.error;
      historyEntry.completedAt = new Date();
      historyEntry.duration = historyEntry.completedAt.getTime() - historyEntry.startedAt.getTime();
      
      // 保存历史
      await this.saveInstanceHistory(context.instanceId, historyEntry);
      
      if (!result.success) {
        throw new Error(result.error || 'Node execution failed');
      }
      
      // 如果需要等待，暂停执行
      if (result.shouldWait) {
        return;
      }
      
      // 更新变量
      if (result.output !== undefined) {
        context.variables.set(currentNode.id, result.output);
      }
      
      // 记录补偿节点
      if (currentNode.config.compensationNodeId) {
        const stack = this.compensationStacks.get(context.instanceId) || [];
        stack.push(currentNode.id);
        this.compensationStacks.set(context.instanceId, stack);
      }
      
      // 移动到下一个节点
      context.currentStep = result.nextNodeId || this.findNextNode(workflow, currentNode.id);
      
      // 检查是否完成
      if (!context.currentStep || context.currentStep === 'end') {
        await this.completeInstance(context);
      } else {
        // 继续执行
        await this.executeNextStep(context);
      }
    } catch (error) {
      historyEntry.status = 'failed';
      historyEntry.error = error.message;
      historyEntry.completedAt = new Date();
      
      await this.handleInstanceError(context, error);
    }
  }

  /**
   * 完成实例
   */
  private async completeInstance(context: ExecutionContext): Promise<void> {
    context.status = 'completed';
    context.completedAt = new Date();
    
    this.runningInstances.delete(context.instanceId);
    this.compensationStacks.delete(context.instanceId);
    
    await this.saveInstance(context);
    this.eventEmitter.emit('workflow.completed', context);
    
    this.logger.log(`Instance ${context.instanceId} completed`);
  }

  /**
   * 处理实例错误
   */
  private async handleInstanceError(context: ExecutionContext, error: Error): Promise<void> {
    context.error = {
      code: 'EXECUTION_ERROR',
      message: error.message,
      nodeId: context.currentStep,
      occurredAt: new Date(),
    };
    
    // 检查是否需要补偿
    const workflow = await this.getWorkflowDefinition(context.workflowId);
    if (workflow?.settings.compensationEnabled) {
      await this.startCompensation(context);
    } else {
      context.status = 'failed';
      this.runningInstances.delete(context.instanceId);
      
      await this.saveInstance(context);
      this.eventEmitter.emit('workflow.failed', context);
    }
    
    this.logger.error(`Instance ${context.instanceId} failed: ${error.message}`);
  }

  /**
   * 开始补偿
   */
  private async startCompensation(context: ExecutionContext): Promise<void> {
    context.status = 'compensating';
    
    const stack = this.compensationStacks.get(context.instanceId) || [];
    const workflow = await this.getWorkflowDefinition(context.workflowId);
    
    for (const nodeId of stack.reverse()) {
      const node = workflow?.nodes.find(n => n.id === nodeId);
      if (node?.config.compensationNodeId) {
        const compensationNode = workflow?.nodes.find(n => n.id === node.config.compensationNodeId);
        if (compensationNode) {
          const executor = this.executors.get(compensationNode.type);
          if (executor?.compensate) {
            try {
              await executor.compensate(context, compensationNode.config);
              await this.recordCompensation(context.instanceId, nodeId, compensationNode.id, 'completed');
            } catch (error) {
              await this.recordCompensation(context.instanceId, nodeId, compensationNode.id, 'failed', error.message);
            }
          }
        }
      }
    }
    
    context.status = 'failed';
    this.runningInstances.delete(context.instanceId);
    this.compensationStacks.delete(context.instanceId);
    
    await this.saveInstance(context);
    this.eventEmitter.emit('workflow.compensated', context);
  }

  /**
   * 处理审批结果
   */
  async handleApproval(instanceId: string, approver: string, approved: boolean, comment?: string): Promise<void> {
    const context = this.waitingInstances.get(instanceId);
    if (!context) {
      throw new Error('Instance not found or not waiting');
    }
    
    // 从等待队列移回运行队列
    this.waitingInstances.delete(instanceId);
    context.status = approved ? 'running' : 'cancelled';
    this.runningInstances.set(instanceId, context);
    
    // 记录审批结果
    context.variables.set(`approval_${approver}`, {
      approved,
      comment,
      timestamp: new Date(),
    });
    
    if (approved) {
      // 继续执行
      this.executeNextStep(context).catch(error => {
        this.logger.error(`Failed to resume instance ${instanceId}`, error);
        this.handleInstanceError(context, error);
      });
    } else {
      // 取消流程
      await this.cancelInstance(context);
    }
  }

  /**
   * 取消实例
   */
  private async cancelInstance(context: ExecutionContext): Promise<void> {
    context.status = 'cancelled';
    context.completedAt = new Date();
    
    this.runningInstances.delete(context.instanceId);
    this.waitingInstances.delete(context.instanceId);
    this.compensationStacks.delete(context.instanceId);
    
    await this.saveInstance(context);
    this.eventEmitter.emit('workflow.cancelled', context);
  }

  /**
   * 处理审批超时
   */
  private async handleApprovalTimeout(instanceId: string): Promise<void> {
    const context = this.waitingInstances.get(instanceId);
    if (!context) {
      return;
    }
    
    // 根据配置决定是否自动批准或拒绝
    await this.handleApproval(instanceId, 'system', false, 'Approval timeout');
  }

  /**
   * 重试失败的实例
   */
  async retryInstance(instanceId: string): Promise<void> {
    const instance = await this.getInstance(instanceId);
    if (!instance || instance.status !== 'failed') {
      throw new Error('Instance not found or not in failed state');
    }
    
    if (instance.retryCount >= 3) {
      throw new Error('Maximum retry attempts exceeded');
    }
    
    // 查找失败的节点
    const failedStep = instance.history.find(h => h.status === 'failed');
    if (!failedStep) {
      throw new Error('No failed step found');
    }
    
    // 重置上下文
    const context: ExecutionContext = {
      ...instance,
      status: 'running',
      currentStep: failedStep.nodeId,
      retryCount: instance.retryCount + 1,
      history: instance.history.slice(0, instance.history.indexOf(failedStep)),
    };
    
    this.runningInstances.set(instanceId, context);
    await this.saveInstance(context);
    
    // 重新执行
    this.executeNextStep(context).catch(error => {
      this.logger.error(`Failed to retry instance ${instanceId}`, error);
      this.handleInstanceError(context, error);
    });
  }

  /**
   * 安全执行脚本
   */
  private async executeScriptSafely(
    script: string,
    language: string,
    variables: Map<string, any>
  ): Promise<any> {
    // 使用沙箱环境执行脚本
    // 这里简化处理，实际应该使用更安全的沙箱
    const vm = require('vm');
    const context = vm.createContext({
      ...Object.fromEntries(variables),
      console: console,
    });
    
    const result = vm.runInNewContext(script, context);
    return result;
  }

  /**
   * 评估表达式
   */
  private evaluateExpression(expression: string, variables: Map<string, any>): boolean {
    // 简化的表达式评估
    // 实际应该使用更强大的表达式引擎
    const vm = require('vm');
    const context = vm.createContext({
      ...Object.fromEntries(variables),
    });
    
    return vm.runInNewContext(expression, context);
  }

  /**
   * 应用数据转换
   */
  private applyTransformation(variables: Map<string, any>, transformation: any): any {
    // 实现各种数据转换逻辑
    return transformation;
  }

  /**
   * 发送通知
   */
  private async sendNotification(channels: string[], template: string, data: any): Promise<void> {
    // 实现多渠道通知发送
    this.logger.log(`Sending notification to ${channels.join(', ')}`);
  }

  /**
   * 发送审批请求
   */
  private async sendApprovalRequest(context: ExecutionContext, approvers: string[]): Promise<void> {
    // 发送审批通知
    this.logger.log(`Sending approval request to ${approvers.join(', ')}`);
  }

  /**
   * 查找下一个节点
   */
  private findNextNode(workflow: any, currentNodeId: string): string | null {
    const connection = workflow.connections.find(
      c => c.sourceNodeId === currentNodeId
    );
    return connection?.targetNodeId || null;
  }

  /**
   * 序列化变量
   */
  private serializeVariables(variables: Map<string, any>): any {
    return Object.fromEntries(variables);
  }

  /**
   * 注册执行器
   */
  registerExecutor(type: string, executor: NodeExecutor): void {
    this.executors.set(type, executor);
  }

  /**
   * 获取工作流定义
   */
  private async getWorkflowDefinition(workflowId: string): Promise<any> {
    // 从数据库加载工作流定义
    return null;
  }

  /**
   * 保存实例
   */
  private async saveInstance(context: ExecutionContext): Promise<void> {
    // 保存到数据库
    await this.redis.set(
      `workflow:instance:${context.instanceId}`,
      JSON.stringify(context),
      'EX',
      7 * 24 * 3600
    );
  }

  /**
   * 获取实例
   */
  private async getInstance(instanceId: string): Promise<ExecutionContext | null> {
    const data = await this.redis.get(`workflow:instance:${instanceId}`);
    return data ? JSON.parse(data) : null;
  }

  /**
   * 保存实例历史
   */
  private async saveInstanceHistory(instanceId: string, history: ExecutionHistory): Promise<void> {
    // 保存到数据库
  }

  /**
   * 记录补偿
   */
  private async recordCompensation(
    instanceId: string,
    nodeId: string,
    compensationNodeId: string,
    status: 'completed' | 'failed',
    error?: string
  ): Promise<void> {
    // 保存补偿记录
  }

  /**
   * 执行分支
   */
  private async executeBranch(context: ExecutionContext, branch: any): Promise<any> {
    // 实现并行分支执行
    return null;
  }

  /**
   * 设置Redis订阅
   */
  private setupRedisSubscriptions(): void {
    // 实现跨实例同步
  }

  /**
   * 定期清理
   */
  @Interval(3600000)
  async cleanup(): Promise<void> {
    // 清理过期的实例
    this.logger.log('Cleaning up workflow engine');
  }

  /**
   * 健康检查
   */
  async healthCheck(): Promise<{ running: number; waiting: number }> {
    return {
      running: this.runningInstances.size,
      waiting: this.waitingInstances.size,
    };
  }
}