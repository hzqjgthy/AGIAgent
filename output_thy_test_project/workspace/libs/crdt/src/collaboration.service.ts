import { Injectable, Logger } from '@nestjs/common';
import * as Y from 'yjs';
import { Redis } from 'ioredis';

/**
 * 协作会话信息
 */
export interface CollaborationSession {
  id: string;
  documentId: string;
  participants: Map<string, Participant>;
  cursorPositions: Map<string, CursorPosition>;
  activeBlocks: Map<string, Set<string>>;
  presence: Map<string, PresenceStatus>;
  startedAt: Date;
  lastActivityAt: Date;
}

export interface Participant {
  userId: string;
  userName: string;
  userColor: string;
  socketId: string;
  joinedAt: Date;
  lastHeartbeat: Date;
}

export interface CursorPosition {
  blockId: string;
  offset: number;
  selection?: SelectionRange;
}

export interface SelectionRange {
  startBlockId: string;
  startOffset: number;
  endBlockId: string;
  endOffset: number;
}

export interface PresenceStatus {
  status: 'online' | 'away' | 'offline';
  lastSeen: Date;
  currentBlockId?: string;
}

/**
 * CRDT操作记录
 */
export interface CROTDOperation {
  type: 'insert' | 'delete' | 'update';
  path: string[];
  value?: any;
  length?: number;
  clientId: string;
  clock: number;
  timestamp: Date;
}

/**
 * 文档快照
 */
export interface DocumentSnapshot {
  documentId: string;
  state: Uint8Array;
  version: number;
  timestamp: Date;
}

/**
 * CRDT协作服务
 * 基于Yjs实现实时协作编辑
 */
@Injectable()
export class CollaborationService {
  private readonly logger = new Logger(CollaborationService.name);
  
  // 文档缓存：documentId -> Y.Doc
  private documents = new Map<string, Y.Doc>();
  
  // 协作会话：documentId -> CollaborationSession
  private sessions = new Map<string, CollaborationSession>();
  
  // 客户端映射：socketId -> { userId, documentId }
  private clientMap = new Map<string, { userId: string; documentId: string }>();
  
  // 操作日志：documentId -> Array<CROTDOperation>
  private operationLogs = new Map<string, CROTDOperation[]>();
  
  // Redis用于分布式同步
  private redis: Redis;
  private redisSubscriber: Redis;
  private redisPublisher: Redis;

  constructor() {
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });

    this.redisSubscriber = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });

    this.redisPublisher = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });

    this.setupRedisSubscriptions();
  }

  /**
   * 设置Redis订阅
   */
  private setupRedisSubscriptions(): void {
    this.redisSubscriber.subscribe('collaboration:updates', (err) => {
      if (err) {
        this.logger.error('Failed to subscribe to collaboration:updates', err);
      }
    });

    this.redisSubscriber.on('message', (channel, message) => {
      if (channel === 'collaboration:updates') {
        this.handleRemoteUpdate(JSON.parse(message));
      }
    });
  }

  /**
   * 创建或加载文档
   */
  async createOrLoadDocument(documentId: string, initialState?: Uint8Array): Promise<Y.Doc> {
    let doc = this.documents.get(documentId);
    
    if (!doc) {
      doc = new Y.Doc();
      
      if (initialState) {
        Y.applyUpdate(doc, initialState);
      }
      
      // 设置更新监听器
      doc.on('update', (update: Uint8Array, origin: any) => {
        this.handleDocumentUpdate(documentId, update, origin);
      });
      
      this.documents.set(documentId, doc);
      
      // 创建协作会话
      await this.createSession(documentId);
      
      this.logger.log(`Document loaded: ${documentId}`);
    }
    
    return doc;
  }

  /**
   * 处理文档更新
   */
  private async handleDocumentUpdate(
    documentId: string,
    update: Uint8Array,
    origin: any
  ): Promise<void> {
    // 记录操作日志
    await this.recordOperation(documentId, update, origin);
    
    // 持久化更新
    await this.persistUpdate(documentId, update);
    
    // 广播更新到其他实例
    await this.broadcastUpdate(documentId, update, origin);
  }

  /**
   * 记录操作日志
   */
  private async recordOperation(
    documentId: string,
    update: Uint8Array,
    origin: any
  ): Promise<void> {
    const ops = this.operationLogs.get(documentId) || [];
    
    // 解析Yjs更新获取详细信息
    const decodedUpdate = Y.decodeUpdate(update);
    const operation: CROTDOperation = {
      type: this.inferOperationType(decodedUpdate),
      path: [],
      value: decodedUpdate,
      clientId: origin?.clientId || 'system',
      clock: Date.now(),
      timestamp: new Date(),
    };
    
    ops.push(operation);
    
    // 保留最近1000条操作
    if (ops.length > 1000) {
      ops.shift();
    }
    
    this.operationLogs.set(documentId, ops);
  }

  /**
   * 推断操作类型
   */
  private inferOperationType(update: any): 'insert' | 'delete' | 'update' {
    // 简化处理，实际需要根据Yjs的更新结构判断
    return 'update';
  }

  /**
   * 持久化更新到数据库
   */
  private async persistUpdate(documentId: string, update: Uint8Array): Promise<void> {
    try {
      // 保存到MongoDB或其他持久化存储
      const key = `doc:update:${documentId}:${Date.now()}`;
      await this.redis.set(key, Buffer.from(update), 'EX', 7 * 24 * 3600); // 7天过期
      
      // 更新文档状态
      const doc = this.documents.get(documentId);
      if (doc) {
        const state = Y.encodeStateAsUpdate(doc);
        await this.redis.set(`doc:state:${documentId}`, Buffer.from(state));
      }
    } catch (error) {
      this.logger.error(`Failed to persist update for document ${documentId}`, error);
    }
  }

  /**
   * 广播更新到其他实例
   */
  private async broadcastUpdate(
    documentId: string,
    update: Uint8Array,
    origin: any
  ): Promise<void> {
    try {
      const message = JSON.stringify({
        documentId,
        update: Array.from(update),
        origin: origin?.clientId,
      });
      
      await this.redisPublisher.publish('collaboration:updates', message);
    } catch (error) {
      this.logger.error('Failed to broadcast update', error);
    }
  }

  /**
   * 处理远程更新
   */
  private async handleRemoteUpdate(message: any): Promise<void> {
    const { documentId, update, origin } = message;
    
    // 如果是本实例发起的更新，忽略
    if (origin === this.getInstanceId()) {
      return;
    }
    
    const doc = this.documents.get(documentId);
    if (doc) {
      Y.applyUpdate(doc, Uint8Array.from(update));
    }
  }

  /**
   * 用户加入协作会话
   */
  async joinSession(
    documentId: string,
    userId: string,
    userName: string,
    socketId: string
  ): Promise<CollaborationSession> {
    const session = this.sessions.get(documentId);
    if (!session) {
      throw new Error('Session not found');
    }
    
    const participant: Participant = {
      userId,
      userName,
      userColor: this.generateUserColor(userId),
      socketId,
      joinedAt: new Date(),
      lastHeartbeat: new Date(),
    };
    
    session.participants.set(socketId, participant);
    session.lastActivityAt = new Date();
    
    // 记录客户端映射
    this.clientMap.set(socketId, { userId, documentId });
    
    this.logger.log(`User ${userId} joined session ${documentId}`);
    
    return session;
  }

  /**
   * 用户离开协作会话
   */
  async leaveSession(documentId: string, socketId: string): Promise<void> {
    const session = this.sessions.get(documentId);
    if (!session) {
      return;
    }
    
    session.participants.delete(socketId);
    session.cursorPositions.delete(socketId);
    session.lastActivityAt = new Date();
    
    // 清理客户端映射
    this.clientMap.delete(socketId);
    
    // 如果没有参与者了，可以选择清理会话
    if (session.participants.size === 0) {
      // 延迟清理，避免频繁创建销毁
      setTimeout(() => {
        if (session.participants.size === 0) {
          this.closeSession(documentId);
        }
      }, 5 * 60 * 1000); // 5分钟后清理
    }
    
    this.logger.log(`Socket ${socketId} left session ${documentId}`);
  }

  /**
   * 更新光标位置
   */
  async updateCursorPosition(
    documentId: string,
    socketId: string,
    position: CursorPosition
  ): Promise<void> {
    const session = this.sessions.get(documentId);
    if (!session) {
      return;
    }
    
    session.cursorPositions.set(socketId, position);
    session.lastActivityAt = new Date();
  }

  /**
   * 更新活跃Block
   */
  async updateActiveBlock(
    documentId: string,
    socketId: string,
    blockId: string
  ): Promise<void> {
    const session = this.sessions.get(documentId);
    if (!session) {
      return;
    }
    
    // 从旧的Block中移除
    const activeBlocks = session.activeBlocks;
    for (const [block, users] of activeBlocks.entries()) {
      users.delete(socketId);
      if (users.size === 0) {
        activeBlocks.delete(block);
      }
    }
    
    // 添加到新的Block
    if (!activeBlocks.has(blockId)) {
      activeBlocks.set(blockId, new Set());
    }
    activeBlocks.get(blockId)!.add(socketId);
    
    // 更新presence
    const presence = session.presence.get(socketId);
    if (presence) {
      presence.currentBlockId = blockId;
      presence.lastSeen = new Date();
    }
    
    session.lastActivityAt = new Date();
  }

  /**
   * 获取文档状态
   */
  async getDocumentState(documentId: string): Promise<Uint8Array> {
    const doc = this.documents.get(documentId);
    if (!doc) {
      throw new Error('Document not found');
    }
    
    return Y.encodeStateAsUpdate(doc);
  }

  /**
   * 应用更新
   */
  async applyUpdate(documentId: string, update: Uint8Array): Promise<void> {
    const doc = this.documents.get(documentId);
    if (!doc) {
      throw new Error('Document not found');
    }
    
    Y.applyUpdate(doc, update);
  }

  /**
   * 获取协作会话信息
   */
  getSession(documentId: string): CollaborationSession | undefined {
    return this.sessions.get(documentId);
  }

  /**
   * 获取操作历史
   */
  getOperationHistory(documentId: string, limit: number = 100): CROTDOperation[] {
    const ops = this.operationLogs.get(documentId) || [];
    return ops.slice(-limit);
  }

  /**
   * 创建文档快照
   */
  async createSnapshot(documentId: string): Promise<DocumentSnapshot> {
    const doc = this.documents.get(documentId);
    if (!doc) {
      throw new Error('Document not found');
    }
    
    const state = Y.encodeStateAsUpdate(doc);
    
    const snapshot: DocumentSnapshot = {
      documentId,
      state,
      version: this.getDocumentVersion(doc),
      timestamp: new Date(),
    };
    
    // 保存快照到持久化存储
    await this.saveSnapshot(snapshot);
    
    return snapshot;
  }

  /**
   * 恢复文档快照
   */
  async restoreSnapshot(snapshot: DocumentSnapshot): Promise<void> {
    const doc = new Y.Doc();
    Y.applyUpdate(doc, snapshot.state);
    
    this.documents.set(snapshot.documentId, doc);
    
    // 重新设置监听器
    doc.on('update', (update: Uint8Array, origin: any) => {
      this.handleDocumentUpdate(snapshot.documentId, update, origin);
    });
  }

  /**
   * 获取文档版本
   */
  private getDocumentVersion(doc: Y.Doc): number {
    // 简化处理，实际应该使用更精确的版本计算
    return doc.getClientID();
  }

  /**
   * 保存快照
   */
  private async saveSnapshot(snapshot: DocumentSnapshot): Promise<void> {
    const key = `doc:snapshot:${snapshot.documentId}:${Date.now()}`;
    await this.redis.set(key, Buffer.from(snapshot.state), 'EX', 30 * 24 * 3600); // 30天过期
  }

  /**
   * 创建协作会话
   */
  private async createSession(documentId: string): Promise<void> {
    const session: CollaborationSession = {
      id: this.generateSessionId(),
      documentId,
      participants: new Map(),
      cursorPositions: new Map(),
      activeBlocks: new Map(),
      presence: new Map(),
      startedAt: new Date(),
      lastActivityAt: new Date(),
    };
    
    this.sessions.set(documentId, session);
  }

  /**
   * 关闭协作会话
   */
  private closeSession(documentId: string): void {
    const session = this.sessions.get(documentId);
    if (session) {
      // 清理资源
      session.participants.clear();
      session.cursorPositions.clear();
      session.activeBlocks.clear();
      session.presence.clear();
      
      this.sessions.delete(documentId);
      
      // 可选：卸载文档
      // this.documents.delete(documentId);
      
      this.logger.log(`Session closed for document ${documentId}`);
    }
  }

  /**
   * 生成用户颜色
   */
  private generateUserColor(userId: string): string {
    const colors = [
      '#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8',
      '#F7DC6F', '#BB8FCE', '#85C1E2', '#F8B88B', '#52B788'
    ];
    
    let hash = 0;
    for (let i = 0; i < userId.length; i++) {
      hash = userId.charCodeAt(i) + ((hash << 5) - hash);
    }
    
    return colors[Math.abs(hash) % colors.length];
  }

  /**
   * 生成会话ID
   */
  private generateSessionId(): string {
    return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 获取实例ID
   */
  private getInstanceId(): string {
    return process.env.INSTANCE_ID || 'local';
  }

  /**
   * 心跳检查
   */
  @Interval(30000) // 每30秒
  async heartbeatCheck(): Promise<void> {
    const now = Date.now();
    const timeout = 60000; // 60秒超时
    
    for (const [documentId, session] of this.sessions.entries()) {
      for (const [socketId, participant] of session.participants.entries()) {
        if (now - participant.lastHeartbeat.getTime() > timeout) {
          this.logger.warn(`Participant ${socketId} timeout, removing from session`);
          await this.leaveSession(documentId, socketId);
        }
      }
    }
  }

  /**
   * 清理过期数据
   */
  @Interval(3600000) // 每小时
  async cleanup(): Promise<void> {
    // 清理过期的操作日志
    for (const [documentId, ops] of this.operationLogs.entries()) {
      if (ops.length > 1000) {
        this.operationLogs.set(documentId, ops.slice(-1000));
      }
    }
    
    // 清理无参与者的会话
    for (const [documentId, session] of this.sessions.entries()) {
      if (session.participants.size === 0) {
        const inactiveTime = Date.now() - session.lastActivityAt.getTime();
        if (inactiveTime > 5 * 60 * 1000) { // 5分钟不活动
          this.closeSession(documentId);
        }
      }
    }
    
    this.logger.log('Cleanup completed');
  }
}