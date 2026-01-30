import { Injectable, Logger, OnModuleInit, OnModuleDestroy } from '@nestjs/common';
import { Server, Socket } from 'socket.io';
import { Redis } from 'ioredis';
import { CRDTDocument, CRDTOperation } from './crdt/CRDTDocument';
import { PresenceManager } from './presence.manager';
import { OperationTransform } from './ot/OperationTransform';

/**
 * 协作会话
 */
interface CollaborationSession {
  documentId: string;
  tenantId: string;
  userId: string;
  socketId: string;
  userName: string;
  cursor?: { x: number; y: number };
  selection?: { start: number; end: number };
  focusedBlock?: string;
}

/**
 * 在线用户
 */
interface OnlineUser {
  userId: string;
  userName: string;
  avatar: string;
  color: string;
  cursor?: { x: number; y: number };
  lastSeen: Date;
}

/**
 * 文档协作状态
 */
interface DocumentCollaboration {
  documentId: string;
  crdtDoc: CRDTDocument;
  sessions: Map<string, CollaborationSession>;
  onlineUsers: Map<string, OnlineUser>;
}

/**
 * 协作消息
 */
interface CollaborationMessage {
  type: 'operation' | 'presence' | 'cursor' | 'selection' | 'typing' | 'awareness';
  documentId: string;
  userId: string;
  data: any;
  timestamp: number;
  version?: number;
}

/**
 * 协作服务
 * 管理实时协作会话和操作转换
 */
@Injectable()
export class CollaborationService implements OnModuleInit, OnModuleDestroy {
  private readonly logger = new Logger(CollaborationService.name);
  
  private io: Server;
  private redis: Redis;
  private redisSubscriber: Redis;
  
  // 文档协作状态映射
  private documents = new Map<string, DocumentCollaboration>();
  
  // 在线会话
  private sessions = new Map<string, CollaborationSession>();
  
  // CRDT文档管理
  private crdtManager: Map<string, CRDTDocument>;
  
  // 在线状态管理
  private presenceManager: PresenceManager;
  
  // 操作转换器
  private otEngine: OperationTransform;

  constructor() {
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
    
    this.redisSubscriber = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
    
    this.crdtManager = new Map();
    this.presenceManager = new PresenceManager(this.redis);
    this.otEngine = new OperationTransform();
  }

  async onModuleInit() {
    await this.initialize();
  }

  async onModuleDestroy() {
    await this.cleanup();
  }

  /**
   * 初始化协作服务
   */
  private async initialize(): Promise<void> {
    // 订阅Redis频道以支持多实例协作
    await this.redisSubscriber.subscribe('collaboration:operations', 'collaboration:presence');
    
    this.redisSubscriber.on('message', (channel, message) => {
      this.handleRedisMessage(channel, message);
    });
    
    // 定期清理不活跃的会话
    setInterval(() => this.cleanupInactiveSessions(), 30000); // 30秒
    
    this.logger.log('Collaboration service initialized');
  }

  /**
   * 处理新的WebSocket连接
   */
  async handleConnection(client: Socket, data: {
    documentId: string;
    tenantId: string;
    token: string;
  }): Promise<void> {
    try {
      // 1. 验证token和权限
      const userId = await this.authenticateUser(data.token);
      if (!userId) {
        client.disconnect();
        return;
      }
      
      // 2. 检查用户是否有访问权限
      const hasAccess = await this.checkAccess(data.tenantId, userId, data.documentId);
      if (!hasAccess) {
        client.disconnect();
        return;
      }
      
      // 3. 获取用户信息
      const userInfo = await this.getUserInfo(userId);
      
      // 4. 创建会话
      const session: CollaborationSession = {
        documentId: data.documentId,
        tenantId: data.tenantId,
        userId,
        socketId: client.id,
        userName: userInfo.name,
      };
      
      this.sessions.set(client.id, session);
      
      // 5. 获取或创建文档协作状态
      await this.getOrCreateDocumentState(data.documentId, data.tenantId);
      
      // 6. 加入文档房间
      client.join(`document:${data.documentId}`);
      
      // 7. 发送初始状态
      await this.sendInitialState(client, data.documentId);
      
      // 8. 广播新用户加入
      this.broadcastPresence(data.documentId, {
        type: 'user_joined',
        userId,
        userName: userInfo.name,
        timestamp: Date.now(),
      });
      
      // 9. 设置事件监听
      this.setupClientHandlers(client, session);
      
      this.logger.log(`User connected: ${userId} to document ${data.documentId}`);
      
    } catch (error) {
      this.logger.error('Error handling connection', error);
      client.disconnect();
    }
  }

  /**
   * 处理断开连接
   */
  async handleDisconnect(client: Socket): Promise<void> {
    const session = this.sessions.get(client.id);
    
    if (session) {
      // 离开文档房间
      client.leave(`document:${session.documentId}`);
      
      // 从会话中移除
      this.sessions.delete(client.id);
      
      // 从文档协作状态中移除
      const docState = this.documents.get(session.documentId);
      if (docState) {
        docState.sessions.delete(client.id);
        
        // 广播用户离开
        this.broadcastPresence(session.documentId, {
          type: 'user_left',
          userId: session.userId,
          timestamp: Date.now(),
        });
        
        // 如果没有会话了，清理文档状态
        if (docState.sessions.size === 0) {
          await this.cleanupDocumentState(session.documentId);
        }
      }
      
      // 更新在线状态
      await this.presenceManager.setUserOffline(session.userId, session.documentId);
      
      this.logger.log(`User disconnected: ${session.userId}`);
    }
  }

  /**
   * 处理操作
   */
  async handleOperation(session: CollaborationSession, operation: CRDTOperation): Promise<void> {
    try {
      const docState = this.documents.get(session.documentId);
      if (!docState) {
        this.logger.warn(`Document state not found: ${session.documentId}`);
        return;
      }
      
      // 1. 验证操作
      const isValid = await this.validateOperation(docState.crdtDoc, operation);
      if (!isValid) {
        this.logger.warn(`Invalid operation from user ${session.userId}`);
        return;
      }
      
      // 2. 应用操作转换（如果使用OT）
      const transformedOp = await this.otEngine.transform(
        operation,
        docState.crdtDoc.getVersion()
      );
      
      // 3. 应用操作到CRDT文档
      const result = await docState.crdtDoc.applyOperation(transformedOp);
      
      if (result.success) {
        // 4. 广播操作到其他客户端
        this.broadcastOperation(session.documentId, {
          operation: transformedOp,
          userId: session.userId,
          version: result.newVersion,
          timestamp: Date.now(),
        }, session.socketId);
        
        // 5. 持久化操作
        await this.persistOperation(session.documentId, transformedOp);
        
        // 6. 通过Redis广播到其他实例
        await this.redis.publish('collaboration:operations', JSON.stringify({
          documentId: session.documentId,
          operation: transformedOp,
          userId: session.userId,
        }));
      } else {
        this.logger.error(`Failed to apply operation: ${result.error}`);
      }
      
    } catch (error) {
      this.logger.error('Error handling operation', error);
    }
  }

  /**
   * 处理光标更新
   */
  async handleCursorUpdate(
    session: CollaborationSession,
    cursor: { x: number; y: number }
  ): Promise<void> {
    session.cursor = cursor;
    
    // 广播光标位置
    this.io.to(`document:${session.documentId}`).emit('cursor_update', {
      userId: session.userId,
      cursor,
      timestamp: Date.now(),
    });
    
    // 更新在线状态
    await this.presenceManager.updateCursor(
      session.userId,
      session.documentId,
      cursor
    );
  }

  /**
   * 处理选择更新
   */
  async handleSelectionUpdate(
    session: CollaborationSession,
    selection: { start: number; end: number }
  ): Promise<void> {
    session.selection = selection;
    
    // 广播选择
    this.io.to(`document:${session.documentId}`).emit('selection_update', {
      userId: session.userId,
      selection,
      timestamp: Date.now(),
    });
  }

  /**
   * 处理打字状态
   */
  async handleTyping(session: CollaborationSession, isTyping: boolean): Promise<void> {
    // 广播打字状态
    this.io.to(`document:${session.documentId}`).emit('typing_status', {
      userId: session.userId,
      userName: session.userName,
      isTyping,
      timestamp: Date.now(),
    });
  }

  /**
   * 获取或创建文档状态
   */
  private async getOrCreateDocumentState(
    documentId: string,
    tenantId: string
  ): Promise<DocumentCollaboration> {
    let docState = this.documents.get(documentId);
    
    if (!docState) {
      // 加载或创建CRDT文档
      let crdtDoc = this.crdtManager.get(documentId);
      
      if (!crdtDoc) {
        crdtDoc = new CRDTDocument(documentId, tenantId);
        await crdtDoc.load();
        this.crdtManager.set(documentId, crdtDoc);
      }
      
      // 创建文档协作状态
      docState = {
        documentId,
        crdtDoc,
        sessions: new Map(),
        onlineUsers: new Map(),
      };
      
      this.documents.set(documentId, docState);
    }
    
    return docState;
  }

  /**
   * 发送初始状态
   */
  private async sendInitialState(client: Socket, documentId: string): Promise<void> {
    const docState = this.documents.get(documentId);
    if (!docState) return;
    
    // 发送文档内容
    const document = await docState.crdtDoc.getDocument();
    client.emit('initial_state', {
      document,
      version: docState.crdtDoc.getVersion(),
      onlineUsers: Array.from(docState.onlineUsers.values()),
    });
  }

  /**
   * 广播操作
   */
  private broadcastOperation(
    documentId: string,
    data: any,
    excludeSocketId?: string
  ): void {
    this.io.to(`document:${documentId}`).except(excludeSocketId).emit('operation', data);
  }

  /**
   * 广播在线状态
   */
  private broadcastPresence(documentId: string, data: any): void {
    this.io.to(`document:${documentId}`).emit('presence', data);
  }

  /**
   * 设置客户端事件处理器
   */
  private setupClientHandlers(client: Socket, session: CollaborationSession): void {
    // 操作
    client.on('operation', async (operation) => {
      await this.handleOperation(session, operation);
    });
    
    // 光标
    client.on('cursor_update', async (cursor) => {
      await this.handleCursorUpdate(session, cursor);
    });
    
    // 选择
    client.on('selection_update', async (selection) => {
      await this.handleSelectionUpdate(session, selection);
    });
    
    // 打字状态
    client.on('typing_status', async (isTyping) => {
      await this.handleTyping(session, isTyping);
    });
    
    // 获取在线用户
    client.on('get_online_users', async () => {
      const docState = this.documents.get(session.documentId);
      if (docState) {
        client.emit('online_users', Array.from(docState.onlineUsers.values()));
      }
    });
  }

  /**
   * 处理Redis消息
   */
  private async handleRedisMessage(channel: string, message: string): Promise<void> {
    const data = JSON.parse(message);
    
    if (channel === 'collaboration:operations') {
      // 广播操作到本地客户端
      this.broadcastOperation(data.documentId, {
        operation: data.operation,
        userId: data.userId,
        timestamp: Date.now(),
      });
    } else if (channel === 'collaboration:presence') {
      // 更新在线状态
      await this.presenceManager.handleRemotePresenceUpdate(data);
    }
  }

  /**
   * 验证操作
   */
  private async validateOperation(
    crdtDoc: CRDTDocument,
    operation: CRDTOperation
  ): Promise<boolean> {
    // 验证操作的格式和内容
    if (!operation.type || !operation.blockId) {
      return false;
    }
    
    // 验证版本号
    if (operation.version !== undefined) {
      const currentVersion = crdtDoc.getVersion();
      if (operation.version > currentVersion) {
        this.logger.warn(`Operation version ${operation.version} is ahead of current version ${currentVersion}`);
        return false;
      }
    }
    
    return true;
  }

  /**
   * 持久化操作
   */
  private async persistOperation(
    documentId: string,
    operation: CRDTOperation
  ): Promise<void> {
    // 异步保存到数据库
    // 这里使用消息队列或直接写入
    const key = `collaboration:ops:${documentId}`;
    await this.redis.rpush(key, JSON.stringify(operation));
    await this.redis.expire(key, 86400); // 24小时
  }

  /**
   * 清理文档状态
   */
  private async cleanupDocumentState(documentId: string): Promise<void> {
    const docState = this.documents.get(documentId);
    if (!docState) return;
    
    // 保存最终状态
    await docState.crdtDoc.save();
    
    // 从内存中移除
    this.documents.delete(documentId);
    this.crdtManager.delete(documentId);
    
    this.logger.log(`Cleaned up document state: ${documentId}`);
  }

  /**
   * 清理不活跃会话
   */
  private async cleanupInactiveSessions(): Promise<void> {
    const now = Date.now();
    const timeout = 60000; // 1分钟超时
    
    for (const [socketId, session] of this.sessions.entries()) {
      const lastSeen = await this.presenceManager.getLastSeen(session.userId);
      
      if (lastSeen && (now - lastSeen.getTime()) > timeout) {
        // 断开会话
        const socket = this.io.sockets.sockets.get(socketId);
        if (socket) {
          socket.disconnect();
        }
      }
    }
  }

  /**
   * 认证用户
   */
  private async authenticateUser(token: string): Promise<string | null> {
    // 验证JWT token
    // 这里简化处理
    try {
      const decoded = JSON.parse(Buffer.from(token, 'base64').toString());
      return decoded.userId;
    } catch {
      return null;
    }
  }

  /**
   * 检查访问权限
   */
  private async checkAccess(
    tenantId: string,
    userId: string,
    documentId: string
  ): Promise<boolean> {
    // 调用权限服务检查权限
    // 这里简化处理
    return true;
  }

  /**
   * 获取用户信息
   */
  private async getUserInfo(userId: string): Promise<any> {
    // 从用户服务获取
    return {
      id: userId,
      name: 'User',
      avatar: '',
    };
  }

  /**
   * 清理资源
   */
  private async cleanup(): Promise<void> {
    // 保存所有文档状态
    for (const [documentId, docState] of this.documents.entries()) {
      await docState.crdtDoc.save();
    }
    
    // 断开Redis连接
    await this.redis.quit();
    await this.redisSubscriber.quit();
    
    this.logger.log('Collaboration service cleaned up');
  }
}