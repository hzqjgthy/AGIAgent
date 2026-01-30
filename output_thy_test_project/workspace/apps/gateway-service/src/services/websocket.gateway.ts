import {
  WebSocketGateway,
  WebSocketServer,
  SubscribeMessage,
  OnGatewayInit,
  OnGatewayConnection,
  OnGatewayDisconnect,
  MessageBody,
  ConnectedSocket,
} from '@nestjs/websockets';
import { Server, Socket } from 'socket.io';
import { Logger, UseGuards } from '@nestjs/common';
import { Redis } from 'ioredis';
import { createAdapter } from '@socket.io/redis-adapter';
import { v4 as uuidv4 } from 'uuid';
import { InjectRedis } from '@nestjs-modules/ioredis';
import { CRDTService } from '../services/crdt.service';
import { PresenceService } from '../services/presence.service';

/**
 * WebSocket 消息类型
 */
enum MessageType {
  // 连接管理
  CONNECT = 'connect',
  DISCONNECT = 'disconnect',
  HEARTBEAT = 'heartbeat',
  
  // 文档协作
  DOCUMENT_JOIN = 'document:join',
  DOCUMENT_LEAVE = 'document:leave',
  DOCUMENT_SYNC = 'document:sync',
  DOCUMENT_OPERATION = 'document:operation',
  DOCUMENT_PRESENCE = 'document:presence',
  
  // 光标同步
  CURSOR_UPDATE = 'cursor:update',
  CURSOR_REMOVE = 'cursor:remove',
  
  // 评论
  COMMENT_ADD = 'comment:add',
  COMMENT_UPDATE = 'comment:update',
  COMMENT_DELETE = 'comment:delete',
  
  // 通知
  NOTIFICATION_SEND = 'notification:send',
  
  // 工作流
  WORKFLOW_TRIGGER = 'workflow:trigger',
  WORKFLOW_UPDATE = 'workflow:update',
  
  // 错误
  ERROR = 'error',
}

/**
 * 用户会话信息
 */
interface UserSession {
  userId: string;
  tenantId: string;
  socketId: string;
  connectedAt: Date;
  lastHeartbeat: Date;
  subscriptions: Set<string>;
  cursor?: {
    documentId: string;
    blockId: string;
    position: number;
  };
}

/**
 * 在线用户信息
 */
interface OnlineUser {
  userId: string;
  name: string;
  avatar?: string;
  color: string;
  cursor?: {
    blockId: string;
    position: number;
  };
}

/**
 * 操作消息
 */
interface OperationMessage {
  id: string;
  documentId: string;
  userId: string;
  type: string;
  data: any;
  timestamp: number;
}

/**
 * 文档房间信息
 */
interface DocumentRoom {
  documentId: string;
  users: Map<string, OnlineUser>;
  operations: OperationMessage[];
  lastSync: number;
}

/**
 * WebSocket 网关
 * 负责实时通信、协同编辑、在线状态管理
 * 
 * 功能：
 * - 文档协作编辑
 * - 光标同步
 * - 在线用户显示
 * - 实时通知
 * - 工作流触发
 * - 心跳保活
 * - 自动重连
 */
@WebSocketGateway({
  cors: {
    origin: '*',
    credentials: true,
  },
  transports: ['websocket', 'polling'],
  pingTimeout: 60000,
  pingInterval: 25000,
})
export class WebsocketGateway
  implements OnGatewayInit, OnGatewayConnection, OnGatewayDisconnect
{
  @WebSocketServer()
  server: Server;

  private readonly logger = new Logger(WebsocketGateway.name);
  
  // 用户会话映射
  private readonly sessions = new Map<string, UserSession>();
  
  // 文档房间映射
  private readonly documentRooms = new Map<string, DocumentRoom>();
  
  // Socket 到用户 ID 映射
  private readonly socketToUser = new Map<string, string>();

  constructor(
    @InjectRedis() private readonly redis: Redis,
    @InjectRedis() private readonly subRedis: Redis,
    @InjectRedis() private readonly pubRedis: Redis,
    private readonly crdtService: CRDTService,
    private readonly presenceService: PresenceService,
  ) {}

  /**
   * 网关初始化
   */
  afterInit(server: Server) {
    // 设置 Redis 适配器（用于多实例同步）
    const redisAdapter = createAdapter(this.pubRedis, this.subRedis, {
      requestsTimeout: 10000,
    });
    server.adapter(redisAdapter);

    this.logger.log('WebSocket Gateway initialized with Redis adapter');
  }

  /**
   * 客户端连接
   */
  async handleConnection(client: Socket) {
    try {
      // 验证 Token
      const token = client.handshake.auth.token || client.handshake.headers.authorization;
      if (!token) {
        client.disconnect();
        return;
      }

      // 解析用户信息（这里应该验证 JWT）
      const user = await this.authenticateUser(token);
      if (!user) {
        client.disconnect();
        return;
      }

      // 创建会话
      const session: UserSession = {
        userId: user.userId,
        tenantId: user.tenantId,
        socketId: client.id,
        connectedAt: new Date(),
        lastHeartbeat: new Date(),
        subscriptions: new Set(),
      };

      this.sessions.set(client.id, session);
      this.socketToUser.set(client.id, user.userId);

      // 加入用户房间
      await client.join(`user:${user.userId}`);
      
      // 加入租户房间
      await client.join(`tenant:${user.tenantId}`);

      // 更新在线状态
      await this.presenceService.setUserOnline(user.userId, user.tenantId, client.id);

      // 发送连接成功消息
      client.emit(MessageType.CONNECT, {
        socketId: client.id,
        userId: user.userId,
        timestamp: Date.now(),
      });

      this.logger.debug(`User ${user.userId} connected with socket ${client.id}`);
    } catch (error) {
      this.logger.error(`Connection error: ${error.message}`);
      client.disconnect();
    }
  }

  /**
   * 客户端断开
   */
  async handleDisconnect(client: Socket) {
    const session = this.sessions.get(client.id);
    if (!session) return;

    // 离开所有文档房间
    for (const documentId of session.subscriptions) {
      await this.leaveDocumentRoom(client, documentId);
    }

    // 更新离线状态（延迟，用于处理重连）
    setTimeout(async () => {
      // 检查是否还有其他连接
      const hasOtherConnections = Array.from(this.sessions.values())
        .some(s => s.userId === session.userId && s.socketId !== client.id);
      
      if (!hasOtherConnections) {
        await this.presenceService.setUserOffline(session.userId);
      }
    }, 5000);

    // 清理会话
    this.sessions.delete(client.id);
    this.socketToUser.delete(client.id);

    this.logger.debug(`User ${session.userId} disconnected (socket: ${client.id})`);
  }

  /**
   * 加入文档协作
   */
  @SubscribeMessage(MessageType.DOCUMENT_JOIN)
  async handleJoinDocument(
    @ConnectedSocket() client: Socket,
    @MessageBody() data: { documentId: string },
  ) {
    const session = this.sessions.get(client.id);
    if (!session) return;

    const { documentId } = data;

    // 检查权限
    const hasPermission = await this.checkDocumentPermission(
      session.userId,
      documentId,
      'read',
    );
    if (!hasPermission) {
      client.emit(MessageType.ERROR, {
        code: 'PERMISSION_DENIED',
        message: 'You do not have permission to access this document',
      });
      return;
    }

    // 加入文档房间
    await client.join(`document:${documentId}`);
    session.subscriptions.add(documentId);

    // 获取或创建文档房间
    let room = this.documentRooms.get(documentId);
    if (!room) {
      room = {
        documentId,
        users: new Map(),
        operations: [],
        lastSync: Date.now(),
      };
      this.documentRooms.set(documentId, room);
    }

    // 添加用户到房间
    const userInfo = await this.getUserInfo(session.userId);
    const onlineUser: OnlineUser = {
      userId: session.userId,
      name: userInfo?.fullName || session.userId,
      avatar: userInfo?.avatarUrl,
      color: this.generateUserColor(session.userId),
    };
    room.users.set(session.userId, onlineUser);

    // 发送当前文档状态
    const blocks = await this.crdtService.getDocumentState(documentId);
    client.emit(MessageType.DOCUMENT_SYNC, {
      documentId,
      blocks,
      users: Array.from(room.users.values()),
      timestamp: Date.now(),
    });

    // 广播用户加入
    client.to(`document:${documentId}`).emit(MessageType.DOCUMENT_PRESENCE, {
      type: 'user_joined',
      user: onlineUser,
      timestamp: Date.now(),
    });

    this.logger.debug(`User ${session.userId} joined document ${documentId}`);
  }

  /**
   * 离开文档协作
   */
  @SubscribeMessage(MessageType.DOCUMENT_LEAVE)
  async handleLeaveDocument(
    @ConnectedSocket() client: Socket,
    @MessageBody() data: { documentId: string },
  ) {
    await this.leaveDocumentRoom(client, data.documentId);
  }

  /**
   * 处理文档操作
   */
  @SubscribeMessage(MessageType.DOCUMENT_OPERATION)
  async handleDocumentOperation(
    @ConnectedSocket() client: Socket,
    @MessageBody() operation: any,
  ) {
    const session = this.sessions.get(client.id);
    if (!session) return;

    const { documentId } = operation;

    // 检查权限
    const hasPermission = await this.checkDocumentPermission(
      session.userId,
      documentId,
      'edit',
    );
    if (!hasPermission) {
      client.emit(MessageType.ERROR, {
        code: 'PERMISSION_DENIED',
        message: 'You do not have permission to edit this document',
      });
      return;
    }

    // 创建操作消息
    const operationMessage: OperationMessage = {
      id: uuidv4(),
      documentId,
      userId: session.userId,
      type: operation.type,
      data: operation.data,
      timestamp: Date.now(),
    };

    try {
      // 应用 CRDT 操作
      await this.crdtService.applyOperation(operationMessage);

      // 广播操作到房间内其他用户
      client.to(`document:${documentId}`).emit(MessageType.DOCUMENT_OPERATION, {
        ...operationMessage,
        userId: session.userId, // 不暴露完整用户信息
      });

      this.logger.debug(`Operation applied to document ${documentId} by user ${session.userId}`);
    } catch (error) {
      client.emit(MessageType.ERROR, {
        code: 'OPERATION_FAILED',
        message: error.message,
      });
    }
  }

  /**
   * 处理光标更新
   */
  @SubscribeMessage(MessageType.CURSOR_UPDATE)
  async handleCursorUpdate(
    @ConnectedSocket() client: Socket,
    @MessageBody() data: { documentId: string; blockId: string; position: number },
  ) {
    const session = this.sessions.get(client.id);
    if (!session) return;

    const room = this.documentRooms.get(data.documentId);
    if (!room) return;

    const user = room.users.get(session.userId);
    if (user) {
      user.cursor = {
        blockId: data.blockId,
        position: data.position,
      };

      // 广播光标位置
      client.to(`document:${data.documentId}`).emit(MessageType.CURSOR_UPDATE, {
        userId: session.userId,
        blockId: data.blockId,
        position: data.position,
      });
    }
  }

  /**
   * 心跳保活
   */
  @SubscribeMessage(MessageType.HEARTBEAT)
  handleHeartbeat(@ConnectedSocket() client: Socket) {
    const session = this.sessions.get(client.id);
    if (session) {
      session.lastHeartbeat = new Date();
      client.emit(MessageType.HEARTBEAT, { timestamp: Date.now() });
    }
  }

  /**
   * 发送通知给特定用户
   */
  async sendNotificationToUser(userId: string, notification: any) {
    this.server.to(`user:${userId}`).emit(MessageType.NOTIFICATION_SEND, notification);
  }

  /**
   * 发送通知给租户
   */
  async sendNotificationToTenant(tenantId: string, notification: any) {
    this.server.to(`tenant:${tenantId}`).emit(MessageType.NOTIFICATION_SEND, notification);
  }

  /**
   * 广播文档更新
   */
  async broadcastDocumentUpdate(documentId: string, update: any) {
    this.server.to(`document:${documentId}`).emit(MessageType.DOCUMENT_SYNC, update);
  }

  /**
   * 离开文档房间
   */
  private async leaveDocumentRoom(client: Socket, documentId: string) {
    const session = this.sessions.get(client.id);
    if (!session) return;

    await client.leave(`document:${documentId}`);
    session.subscriptions.delete(documentId);

    const room = this.documentRooms.get(documentId);
    if (room) {
      room.users.delete(session.userId);

      // 广播用户离开
      client.to(`document:${documentId}`).emit(MessageType.DOCUMENT_PRESENCE, {
        type: 'user_left',
        userId: session.userId,
        timestamp: Date.now(),
      });

      // 如果房间为空，清理
      if (room.users.size === 0) {
        this.documentRooms.delete(documentId);
      }
    }
  }

  /**
   * 验证用户
   */
  private async authenticateUser(token: string): Promise<{
    userId: string;
    tenantId: string;
  } | null> {
    try {
      // 这里应该验证 JWT Token
      // 简化实现，实际应该从 JWT 中解析
      const decoded = JSON.parse(Buffer.from(token.split('.')[1], 'base64').toString());
      return {
        userId: decoded.sub,
        tenantId: decoded.tenantId,
      };
    } catch {
      return null;
    }
  }

  /**
   * 获取用户信息
   */
  private async getUserInfo(userId: string) {
    // 从缓存或数据库获取用户信息
    const cached = await this.redis.get(`user:${userId}`);
    if (cached) {
      return JSON.parse(cached);
    }
    return null;
  }

  /**
   * 检查文档权限
   */
  private async checkDocumentPermission(
    userId: string,
    documentId: string,
    permission: 'read' | 'edit' | 'admin',
  ): Promise<boolean> {
    // 从权限服务检查
    const key = `permission:${documentId}:${userId}`;
    const cached = await this.redis.get(key);
    if (cached) {
      const permissions = JSON.parse(cached);
      return permissions.includes(permission);
    }
    
    // 默认允许（实际应该查询权限服务）
    return true;
  }

  /**
   * 生成用户颜色
   */
  private generateUserColor(userId: string): string {
    const colors = [
      '#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A', '#98D8C8',
      '#F7DC6F', '#BB8FCE', '#85C1E9', '#F8B739', '#52B788'
    ];
    const hash = userId.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0);
    return colors[hash % colors.length];
  }
}