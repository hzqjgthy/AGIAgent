import { Injectable, Logger } from '@nestjs/common';
import { Cron, CronExpression } from '@nestjs/schedule';
import { InjectRedis } from '@nestjs-modules/ioredis';
import Redis from 'ioredis';
import { Block, BlockType } from '@shared/entities/document.entity';
import { v4 as uuidv4 } from 'uuid';

/**
 * CRDT 操作类型
 */
enum CRDTOperationType {
  INSERT = 'insert',
  DELETE = 'delete',
  UPDATE = 'update',
  MOVE = 'move',
}

/**
 * CRDT 操作接口
 */
interface CRDTOperation {
  id: string;
  type: CRDTOperationType;
  blockId: string;
  documentId: string;
  replicaId: string;
  lamportClock: number;
  timestamp: number;
  userId: string;
  data: {
    // 插入操作
    insert?: {
      parentId: string;
      prevSiblingId: string;
      nextSiblingId: string;
      block: Partial<Block>;
    };
    // 删除操作
    delete?: {
      blockId: string;
    };
    // 更新操作
    update?: {
      blockId: string;
      content?: any;
      properties?: any;
    };
    // 移动操作
    move?: {
      blockId: string;
      newParentId: string;
      newPrevSiblingId: string;
    };
  };
}

/**
 * 版本向量
 */
interface VersionVector {
  [replicaId: string]: number;
}

/**
 * CRDT 状态
 */
interface CRDTState {
  versionVector: VersionVector;
  blocks: Map<string, Block>;
  tombstones: Set<string>;
}

/**
 * CRDT 协同编辑服务
 * 实现 LWW-Element-Set 和 OR-Set 的混合 CRDT
 * 支持：
 * - 实时协同编辑
 * - 离线编辑
 * - 冲突自动合并
 * - 操作回放
 * - 版本回滚
 */
@Injectable()
export class CRDTService {
  private readonly logger = new Logger(CRDTService.name);
  
  // 文档 CRDT 状态缓存
  private readonly stateCache = new Map<string, CRDTState>();
  
  // 操作日志（用于回放和调试）
  private readonly operationLogs = new Map<string, CRDTOperation[]>();
  
  // 副本 ID（每个服务实例一个）
  private readonly replicaId: string;

  constructor(
    @InjectRedis() private readonly redis: Redis,
  ) {
    this.replicaId = uuidv4();
  }

  /**
   * 应用 CRDT 操作
   */
  async applyOperation(operation: CRDTOperation): Promise<Block[]> {
    const { documentId } = operation;

    // 获取或初始化 CRDT 状态
    let state = await this.getOrCreateState(documentId);

    // 检查操作是否已应用（幂等性）
    if (this.isOperationApplied(state, operation)) {
      this.logger.debug(`Operation ${operation.id} already applied`);
      return Array.from(state.blocks.values());
    }

    // 更新 Lamport 时钟
    state.versionVector[this.replicaId] = Math.max(
      state.versionVector[this.replicaId] || 0,
      operation.lamportClock,
    ) + 1;

    // 应用操作
    const affectedBlocks = await this.applyOperationToState(state, operation);

    // 记录操作日志
    this.logOperation(documentId, operation);

    // 持久化状态
    await this.persistState(documentId, state);

    // 广播操作到其他用户
    await this.broadcastOperation(operation);

    return affectedBlocks;
  }

  /**
   * 批量应用操作（用于离线同步）
   */
  async applyOperations(operations: CRDTOperation[]): Promise<Block[]> {
    // 按拓扑顺序排序
    const sortedOps = this.topologicalSort(operations);

    let allAffectedBlocks: Block[] = [];

    for (const operation of sortedOps) {
      const blocks = await this.applyOperation(operation);
      allAffectedBlocks = allAffectedBlocks.concat(blocks);
    }

    return allAffectedBlocks;
  }

  /**
   * 获取文档当前状态
   */
  async getDocumentState(documentId: string): Promise<Block[]> {
    const state = await this.getOrCreateState(documentId);
    return Array.from(state.blocks.values());
  }

  /**
   * 创建操作
   */
  createOperation(
    type: CRDTOperationType,
    documentId: string,
    userId: string,
    data: CRDTOperation['data'],
  ): CRDTOperation {
    const state = this.stateCache.get(documentId);
    const lamportClock = (state?.versionVector[this.replicaId] || 0) + 1;

    return {
      id: uuidv4(),
      type,
      blockId: data.insert?.block.id || data.update?.blockId || data.delete?.blockId || data.move?.blockId,
      documentId,
      replicaId: this.replicaId,
      lamportClock,
      timestamp: Date.now(),
      userId,
      data,
    };
  }

  /**
   * 获取操作历史
   */
  async getOperationHistory(documentId: string, limit?: number): Promise<CRDTOperation[]> {
    const logs = this.operationLogs.get(documentId) || [];
    return limit ? logs.slice(-limit) : logs;
  }

  /**
   * 回放到指定版本
   */
  async replayToVersion(documentId: string, versionVector: VersionVector): Promise<Block[]> {
    const state = await this.getOrCreateState(documentId);
    const operations = this.operationLogs.get(documentId) || [];

    // 重置状态
    state.blocks.clear();
    state.tombstones.clear();
    state.versionVector = {};

    // 应用操作直到目标版本
    for (const operation of operations) {
      if (this.shouldApplyOperation(operation, versionVector)) {
        await this.applyOperationToState(state, operation);
      }
    }

    await this.persistState(documentId, state);
    return Array.from(state.blocks.values());
  }

  /**
   * 合并两个 CRDT 状态
   */
  async mergeStates(documentId: string, otherState: CRDTState): Promise<Block[]> {
    const state = await this.getOrCreateState(documentId);

    // 合并版本向量（元素级最大值）
    for (const [replicaId, version] of Object.entries(otherState.versionVector)) {
      state.versionVector[replicaId] = Math.max(
        state.versionVector[replicaId] || 0,
        version,
      );
    }

    // 合并块（LWW-Element-Set）
    for (const [blockId, block] of otherState.blocks.entries()) {
      const existing = state.blocks.get(blockId);
      if (!existing || this.compareBlocks(block, existing) > 0) {
        state.blocks.set(blockId, block);
      }
    }

    // 合并墓碑
    for (const blockId of otherState.tombstones) {
      state.tombstones.add(blockId);
    }

    await this.persistState(documentId, state);
    return Array.from(state.blocks.values());
  }

  /**
   * 检查操作是否已应用
   */
  private isOperationApplied(state: CRDTState, operation: CRDTOperation): boolean {
    const replicaVersion = state.versionVector[operation.replicaId] || 0;
    return operation.lamportClock <= replicaVersion;
  }

  /**
   * 应用操作到状态
   */
  private async applyOperationToState(
    state: CRDTState,
    operation: CRDTOperation,
  ): Promise<Block[]> {
    const affectedBlocks: Block[] = [];

    switch (operation.type) {
      case CRDTOperationType.INSERT:
        affectedBlocks.push(...await this.applyInsert(state, operation));
        break;
      case CRDTOperationType.DELETE:
        affectedBlocks.push(...await this.applyDelete(state, operation));
        break;
      case CRDTOperationType.UPDATE:
        affectedBlocks.push(...await this.applyUpdate(state, operation));
        break;
      case CRDTOperationType.MOVE:
        affectedBlocks.push(...await this.applyMove(state, operation));
        break;
    }

    return affectedBlocks;
  }

  /**
   * 应用插入操作
   */
  private async applyInsert(
    state: CRDTState,
    operation: CRDTOperation,
  ): Promise<Block[]> {
    const { insert } = operation.data;
    if (!insert) return [];

    const block: Block = {
      ...insert.block,
      id: insert.block.id || uuidv4(),
      crdt: {
        lamportClock: operation.lamportClock,
        replicaId: operation.replicaId,
        parentId: insert.parentId,
        prevSiblingId: insert.prevSiblingId,
        nextSiblingId: insert.nextSiblingId,
        createdAt: operation.timestamp,
        deleted: false,
        versionVector: { ...state.versionVector },
      },
    } as Block;

    state.blocks.set(block.id, block);
    return [block];
  }

  /**
   * 应用删除操作
   */
  private async applyDelete(
    state: CRDTState,
    operation: CRDTOperation,
  ): Promise<Block[]> {
    const { delete: del } = operation.data;
    if (!del) return [];

    const block = state.blocks.get(del.blockId);
    if (block) {
      block.crdt.deleted = true;
      state.tombstones.add(del.blockId);
      return [block];
    }
    return [];
  }

  /**
   * 应用更新操作
   */
  private async applyUpdate(
    state: CRDTState,
    operation: CRDTOperation,
  ): Promise<Block[]> {
    const { update } = operation.data;
    if (!update) return [];

    const block = state.blocks.get(update.blockId);
    if (block) {
      // LWW-Register：根据时钟决定是否更新
      if (operation.lamportClock > (block.crdt.lamportClock || 0)) {
        if (update.content !== undefined) {
          block.content = update.content;
        }
        if (update.properties !== undefined) {
          block.properties = { ...block.properties, ...update.properties };
        }
        block.crdt.lamportClock = operation.lamportClock;
        block.updatedById = operation.userId;
        return [block];
      }
    }
    return [];
  }

  /**
   * 应用移动操作
   */
  private async applyMove(
    state: CRDTState,
    operation: CRDTOperation,
  ): Promise<Block[]> {
    const { move } = operation.data;
    if (!move) return [];

    const block = state.blocks.get(move.blockId);
    if (block) {
      block.crdt.parentId = move.newParentId;
      block.crdt.prevSiblingId = move.newPrevSiblingId;
      block.parentId = move.newParentId;
      return [block];
    }
    return [];
  }

  /**
   * 比较两个块（用于 LWW）
   */
  private compareBlocks(a: Block, b: Block): number {
    const aClock = a.crdt.lamportClock;
    const bClock = b.crdt.lamportClock;
    
    if (aClock !== bClock) {
      return aClock - bClock;
    }
    
    // 时钟相同时，比较 replicaId
    return a.crdt.replicaId.localeCompare(b.crdt.replicaId);
  }

  /**
   * 拓扑排序操作
   */
  private topologicalSort(operations: CRDTOperation[]): CRDTOperation[] {
    // 按依赖关系排序
    const sorted = [...operations].sort((a, b) => {
      // 先按 Lamport 时钟排序
      if (a.lamportClock !== b.lamportClock) {
        return a.lamportClock - b.lamportClock;
      }
      // 时钟相同时，按 replicaId 排序
      return a.replicaId.localeCompare(b.replicaId);
    });
    return sorted;
  }

  /**
   * 判断是否应该应用操作
   */
  private shouldApplyOperation(
    operation: CRDTOperation,
    targetVersion: VersionVector,
  ): boolean {
    const operationVersion = operation.lamportClock;
    const targetVersionForReplica = targetVersion[operation.replicaId] || 0;
    return operationVersion <= targetVersionForReplica;
  }

  /**
   * 获取或创建状态
   */
  private async getOrCreateState(documentId: string): Promise<CRDTState> {
    let state = this.stateCache.get(documentId);
    
    if (!state) {
      // 尝试从 Redis 加载
      const serialized = await this.redis.get(`crdt:state:${documentId}`);
      
      if (serialized) {
        state = JSON.parse(serialized);
        state.blocks = new Map(Object.entries(state.blocks));
        state.tombstones = new Set(state.tombstones);
      } else {
        state = {
          versionVector: {},
          blocks: new Map(),
          tombstones: new Set(),
        };
      }
      
      this.stateCache.set(documentId, state);
    }
    
    return state;
  }

  /**
   * 持久化状态到 Redis
   */
  private async persistState(documentId: string, state: CRDTState): Promise<void> {
    const serialized = JSON.stringify({
      versionVector: state.versionVector,
      blocks: Object.fromEntries(state.blocks),
      tombstones: Array.from(state.tombstones),
    });
    
    await this.redis.setex(
      `crdt:state:${documentId}`,
      3600, // 1 小时过期
      serialized,
    );
  }

  /**
   * 记录操作日志
   */
  private logOperation(documentId: string, operation: CRDTOperation): void {
    let logs = this.operationLogs.get(documentId) || [];
    logs.push(operation);
    
    // 限制日志大小
    if (logs.length > 10000) {
      logs = logs.slice(-5000);
    }
    
    this.operationLogs.set(documentId, logs);
  }

  /**
   * 广播操作
   */
  private async broadcastOperation(operation: CRDTOperation): Promise<void> {
    // 发布到 Redis 频道
    await this.redis.publish(
      `crdt:operations:${operation.documentId}`,
      JSON.stringify(operation),
    );
  }

  /**
   * 定期清理缓存
   */
  @Cron(CronExpression.EVERY_HOUR)
  private cleanupCache(): void {
    // 清理超过 1 小时未访问的状态
    const now = Date.now();
    const maxAge = 3600000; // 1 小时

    for (const [documentId, state] of this.stateCache.entries()) {
      // 检查是否有活动
      const lastAccess = now; // 应该从状态中获取最后访问时间
      
      if (lastAccess - now > maxAge) {
        // 持久化并清理
        this.persistState(documentId, state);
        this.stateCache.delete(documentId);
        this.logger.debug(`Cleaned up CRDT state for document ${documentId}`);
      }
    }
  }
}