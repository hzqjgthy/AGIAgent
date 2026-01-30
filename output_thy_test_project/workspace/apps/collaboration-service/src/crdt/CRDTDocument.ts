import { Injectable, Logger } from '@nestjs/common';
import { Redis } from 'ioredis';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { Block } from '@collabflow/shared';

/**
 * CRDT操作类型
 */
export enum CRDTOpType {
  INSERT = 'insert',
  DELETE = 'delete',
  UPDATE = 'update',
  MOVE = 'move',
}

/**
 * CRDT操作
 */
export interface CRDTOperation {
  id: string;
  type: CRDTOpType;
  blockId: string;
  version: number;
  timestamp: number;
  userId: string;
  // 操作特定数据
  data?: {
    // INSERT/UPDATE
    content?: any;
    position?: number;
    // DELETE
    parentId?: string;
    // MOVE
    newPosition?: number;
    oldPosition?: number;
  };
  // 因果关系
  causalDependencies?: string[];
}

/**
 * CRDT块状态
 */
interface CRDTBlockState {
  block: Block;
  lamportClock: number;
  tombstoned: boolean;
  operations: string[]; // 操作ID列表
}

/**
 * 文档快照
 */
export interface DocumentSnapshot {
  documentId: string;
  version: number;
  blocks: Block[];
  timestamp: number;
}

/**
 * CRDT文档
 * 实现基于LWW（Last-Write-Wins）的CRDT算法
 * 使用Lamport时钟进行因果排序
 */
@Injectable()
export class CRDTDocument {
  private readonly logger = new Logger(CRDTDocument.name);
  
  private documentId: string;
  private tenantId: string;
  
  // 块状态映射
  private blockStates = new Map<string, CRDTBlockState>();
  
  // Lamport时钟
  private lamportClock: number = 0;
  
  // 操作日志
  private operationLog: CRDTOperation[] = [];
  
  // 操作索引（用于快速查找）
  private operationIndex = new Map<string, CRDTOperation>();
  
  // Redis客户端（用于持久化和分布式同步）
  private redis: Redis;
  
  // 事件发射器
  private eventHandlers = new Map<string, Function[]>();

  constructor(documentId: string, tenantId: string) {
    this.documentId = documentId;
    this.tenantId = tenantId;
    
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
  }

  /**
   * 初始化文档
   */
  async initialize(): Promise<void> {
    try {
      // 从Redis或数据库加载文档状态
      await this.load();
      
      this.logger.log(`CRDT document initialized: ${this.documentId}`);
    } catch (error) {
      this.logger.error('Failed to initialize CRDT document', error);
      throw error;
    }
  }

  /**
   * 应用操作
   */
  async applyOperation(operation: CRDTOperation): Promise<{
    success: boolean;
    newVersion: number;
    error?: string;
  }> {
    try {
      // 1. 更新Lamport时钟
      this.tickClock(operation.timestamp);
      
      // 2. 检查因果关系
      if (!await this.checkCausalDependencies(operation)) {
        return {
          success: false,
          newVersion: this.lamportClock,
          error: 'Causal dependencies not satisfied',
        };
      }
      
      // 3. 检查是否已经应用过（幂等性）
      if (this.operationIndex.has(operation.id)) {
        return {
          success: true,
          newVersion: this.lamportClock,
        };
      }
      
      // 4. 根据操作类型执行相应操作
      let result: CRDTBlockState | null = null;
      
      switch (operation.type) {
        case CRDTOpType.INSERT:
          result = await this.applyInsert(operation);
          break;
        
        case CRDTOpType.DELETE:
          result = await this.applyDelete(operation);
          break;
        
        case CRDTOpType.UPDATE:
          result = await this.applyUpdate(operation);
          break;
        
        case CRDTOpType.MOVE:
          result = await this.applyMove(operation);
          break;
        
        default:
          return {
            success: false,
            newVersion: this.lamportClock,
            error: `Unknown operation type: ${operation.type}`,
          };
      }
      
      // 5. 记录操作
      this.operationLog.push(operation);
      this.operationIndex.set(operation.id, operation);
      
      // 6. 异步持久化
      this.persistAsync(operation);
      
      // 7. 触发事件
      this.emit('update', operation);
      
      return {
        success: true,
        newVersion: this.lamportClock,
      };
      
    } catch (error) {
      this.logger.error('Failed to apply operation', error);
      return {
        success: false,
        newVersion: this.lamportClock,
        error: error.message,
      };
    }
  }

  /**
   * 应用插入操作
   */
  private async applyInsert(operation: CRDTOperation): Promise<CRDTBlockState | null> {
    const { blockId, data } = operation;
    
    // 检查块是否已存在
    if (this.blockStates.has(blockId)) {
      // 块已存在，使用LWW策略决定是否更新
      const existing = this.blockStates.get(blockId)!;
      
      if (existing.lamportClock > this.lamportClock) {
        // 现有的更新，忽略此操作
        return existing;
      }
    }
    
    // 创建新块
    const newBlock: Block = {
      id: blockId,
      type: data?.content?.type || 'text',
      content: data?.content || {},
      parentId: data?.parentId || null,
      position: data?.position || 0,
      createdAt: new Date(operation.timestamp),
      updatedAt: new Date(operation.timestamp),
      createdById: operation.userId,
      updatedById: operation.userId,
    };
    
    // 更新块状态
    const blockState: CRDTBlockState = {
      block: newBlock,
      lamportClock: this.lamportClock,
      tombstoned: false,
      operations: [operation.id],
    };
    
    this.blockStates.set(blockId, blockState);
    
    return blockState;
  }

  /**
   * 应用删除操作
   */
  private async applyDelete(operation: CRDTOperation): Promise<CRDTBlockState | null> {
    const { blockId } = operation;
    
    const blockState = this.blockStates.get(blockId);
    
    if (!blockState) {
      // 块不存在，可能已被删除
      return null;
    }
    
    // 检查LWW
    if (blockState.lamportClock > this.lamportClock) {
      // 现有的更新，忽略此操作
      return blockState;
    }
    
    // 标记为已删除（tombstone）
    blockState.tombstoned = true;
    blockState.lamportClock = this.lamportClock;
    blockState.operations.push(operation.id);
    
    return blockState;
  }

  /**
   * 应用更新操作
   */
  private async applyUpdate(operation: CRDTOperation): Promise<CRDTBlockState | null> {
    const { blockId, data } = operation;
    
    const blockState = this.blockStates.get(blockId);
    
    if (!blockState || blockState.tombstoned) {
      // 块不存在或已删除
      return null;
    }
    
    // 检查LWW
    if (blockState.lamportClock > this.lamportClock) {
      return blockState;
    }
    
    // 更新块内容
    if (data?.content) {
      blockState.block.content = {
        ...blockState.block.content,
        ...data.content,
      };
      blockState.block.updatedAt = new Date(operation.timestamp);
      blockState.block.updatedById = operation.userId;
    }
    
    blockState.lamportClock = this.lamportClock;
    blockState.operations.push(operation.id);
    
    return blockState;
  }

  /**
   * 应用移动操作
   */
  private async applyMove(operation: CRDTOperation): Promise<CRDTBlockState | null> {
    const { blockId, data } = operation;
    
    const blockState = this.blockStates.get(blockId);
    
    if (!blockState || blockState.tombstoned) {
      return null;
    }
    
    // 检查LWW
    if (blockState.lamportClock > this.lamportClock) {
      return blockState;
    }
    
    // 更新位置
    if (data?.newPosition !== undefined) {
      blockState.block.position = data.newPosition;
    }
    
    if (data?.parentId !== undefined) {
      blockState.block.parentId = data.parentId;
    }
    
    blockState.block.updatedAt = new Date(operation.timestamp);
    blockState.block.updatedById = operation.userId;
    blockState.lamportClock = this.lamportClock;
    blockState.operations.push(operation.id);
    
    return blockState;
  }

  /**
   * 检查因果关系
   */
  private async checkCausalDependencies(operation: CRDTOperation): Promise<boolean> {
    if (!operation.causalDependencies || operation.causalDependencies.length === 0) {
      return true;
    }
    
    // 检查所有依赖操作是否已应用
    for (const depId of operation.causalDependencies) {
      if (!this.operationIndex.has(depId)) {
        // 依赖操作未找到，需要等待
        // 可以实现异步等待机制
        return false;
      }
    }
    
    return true;
  }

  /**
   * 获取文档内容
   */
  async getDocument(): Promise<DocumentSnapshot> {
    const blocks = this.getActiveBlocks();
    
    return {
      documentId: this.documentId,
      version: this.lamportClock,
      blocks: this.sortBlocks(blocks),
      timestamp: Date.now(),
    };
  }

  /**
   * 获取所有块
   */
  async getBlocks(): Promise<Block[]> {
    return this.sortBlocks(this.getActiveBlocks());
  }

  /**
   * 获取单个块
   */
  async getBlock(blockId: string): Promise<Block | null> {
    const blockState = this.blockStates.get(blockId);
    
    if (!blockState || blockState.tombstoned) {
      return null;
    }
    
    return blockState.block;
  }

  /**
   * 获取版本号
   */
  getVersion(): number {
    return this.lamportClock;
  }

  /**
   * 获取操作历史
   */
  async getHistory(fromVersion?: number): Promise<CRDTOperation[]> {
    if (fromVersion === undefined) {
      return [...this.operationLog];
    }
    
    return this.operationLog.filter(op => op.version > fromVersion);
  }

  /**
   * 创建操作
   */
  createOperation(
    type: CRDTOpType,
    blockId: string,
    userId: string,
    data?: any,
    dependencies?: string[]
  ): CRDTOperation {
    this.tickClock(Date.now());
    
    return {
      id: this.generateOperationId(),
      type,
      blockId,
      version: this.lamportClock,
      timestamp: Date.now(),
      userId,
      data,
      causalDependencies: dependencies || this.getActiveDependencies(),
    };
  }

  /**
   * 获取活跃依赖
   */
  private getActiveDependencies(): string[] {
    // 返回最近的几个操作ID作为依赖
    const recentOps = this.operationLog.slice(-10);
    return recentOps.map(op => op.id);
  }

  /**
   * 加载文档
   */
  private async load(): Promise<void> {
    try {
      // 从Redis加载
      const key = `crdt:doc:${this.tenantId}:${this.documentId}`;
      const data = await this.redis.get(key);
      
      if (data) {
        const parsed = JSON.parse(data);
        
        // 恢复块状态
        for (const [blockId, blockState] of Object.entries(parsed.blockStates)) {
          this.blockStates.set(blockId, blockState as CRDTBlockState);
        }
        
        // 恢复操作日志
        this.operationLog = parsed.operationLog || [];
        this.operationLog.forEach(op => {
          this.operationIndex.set(op.id, op);
        });
        
        // 恢复时钟
        this.lamportClock = parsed.lamportClock || 0;
      }
      
      // 如果Redis中没有，从数据库加载
      if (this.blockStates.size === 0) {
        await this.loadFromDatabase();
      }
      
    } catch (error) {
      this.logger.error('Failed to load document', error);
    }
  }

  /**
   * 从数据库加载
   */
  private async loadFromDatabase(): Promise<void> {
    // 这里应该调用数据库服务加载块
    // 简化实现
  }

  /**
   * 保存文档
   */
  async save(): Promise<void> {
    const key = `crdt:doc:${this.tenantId}:${this.documentId}`;
    
    const data = {
      documentId: this.documentId,
      tenantId: this.tenantId,
      blockStates: Object.fromEntries(this.blockStates.entries()),
      operationLog: this.operationLog.slice(-1000), // 只保留最近1000条
      lamportClock: this.lamportClock,
      savedAt: Date.now(),
    };
    
    await this.redis.set(key, JSON.stringify(data));
    await this.redis.expire(key, 86400); // 24小时
  }

  /**
   * 异步持久化操作
   */
  private async persistAsync(operation: CRDTOperation): Promise<void> {
    // 使用消息队列异步持久化到数据库
    const queueKey = 'collaboration:persist:queue';
    await this.redis.rpush(queueKey, JSON.stringify({
      documentId: this.documentId,
      tenantId: this.tenantId,
      operation,
    }));
  }

  /**
   * 更新Lamport时钟
   */
  private tickClock(timestamp: number): void {
    this.lamportClock = Math.max(this.lamportClock + 1, timestamp);
  }

  /**
   * 获取活跃的块（非tombstone）
   */
  private getActiveBlocks(): Block[] {
    const blocks: Block[] = [];
    
    for (const blockState of this.blockStates.values()) {
      if (!blockState.tombstoned) {
        blocks.push(blockState.block);
      }
    }
    
    return blocks;
  }

  /**
   * 排序块
   */
  private sortBlocks(blocks: Block[]): Block[] {
    return blocks.sort((a, b) => {
      // 首先按位置排序
      if (a.position !== b.position) {
        return a.position - b.position;
      }
      
      // 位置相同时按ID排序（保证确定性）
      return a.id.localeCompare(b.id);
    });
  }

  /**
   * 生成操作ID
   */
  private generateOperationId(): string {
    return `op_${this.documentId}_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 注册事件监听器
   */
  on(event: string, handler: Function): void {
    if (!this.eventHandlers.has(event)) {
      this.eventHandlers.set(event, []);
    }
    this.eventHandlers.get(event)!.push(handler);
  }

  /**
   * 移除事件监听器
   */
  off(event: string, handler: Function): void {
    const handlers = this.eventHandlers.get(event);
    if (handlers) {
      const index = handlers.indexOf(handler);
      if (index > -1) {
        handlers.splice(index, 1);
      }
    }
  }

  /**
   * 触发事件
   */
  private emit(event: string, data: any): void {
    const handlers = this.eventHandlers.get(event);
    if (handlers) {
      handlers.forEach(handler => handler(data));
    }
  }

  /**
   * 断开连接
   */
  async disconnect(): Promise<void> {
    await this.save();
    await this.redis.quit();
  }

  /**
   * 同步文档状态
   */
  async sync(): Promise<void> {
    await this.save();
  }

  /**
   * 合并远程操作
   */
  async mergeRemote(remoteOps: CRDTOperation[]): Promise<void> {
    for (const op of remoteOps) {
      await this.applyOperation(op);
    }
  }

  /**
   * 获取冲突解决策略
   */
  getConflictResolutionStrategy(): 'last-write-wins' | 'operational-transform' {
    return 'last-write-wins';
  }
}