# 系统架构设计文档

## 1. 总体架构

### 1.1 架构图
```
┌─────────────────────────────────────────────────────────────────────────┐
│                           客户端层 (Client Layer)                        │
├─────────────────────────────────────────────────────────────────────────┤
│  Web App (React)  │  Mobile App (React Native)  │  Desktop App (Electron) │
└─────────────────────────────────────────────────────────────────────────┘
                                    │ HTTPS/WSS
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         API 网关层 (API Gateway)                        │
├─────────────────────────────────────────────────────────────────────────┤
│  负载均衡  │  限流熔断  │  认证鉴权  │  路由分发  │  响应缓存  │  监控   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                ┌───────────────────┼───────────────────┐
                ▼                   ▼                   ▼
┌───────────────────────┐ ┌───────────────────────┐ ┌───────────────────────┐
│   应用服务层 (Services)│ │   应用服务层 (Services)│ │   应用服务层 (Services)│
├───────────────────────┤ ├───────────────────────┤ ├───────────────────────┤
│  Tenant Service       │ │  Document Service     │ │  Workflow Service     │
│  Auth Service         │ │  Database Service     │ │  Search Service       │
│  User Service         │ │  Collaboration Svc    │ │  Integration Service  │
│  Permission Service   │ │  Notification Service │ │  Audit Service        │
└───────────────────────┘ └───────────────────────┘ └───────────────────────┘
                │                   │                   │
                └───────────────────┼───────────────────┘
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          数据层 (Data Layer)                            │
├─────────────────────────────────────────────────────────────────────────┤
│  PostgreSQL    │  MongoDB     │  Redis        │  Elasticsearch         │
│  (结构化数据)   │  (文档数据)   │  (缓存/会话)  │  (全文搜索)            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                ┌───────────────────┼───────────────────┐
                ▼                   ▼                   ▼
┌───────────────────────┐ ┌───────────────────────┐ ┌───────────────────────┐
│   消息队列层 (MQ)      │ │   存储层 (Storage)     │ │   监控层 (Monitoring)  │
├───────────────────────┤ ├───────────────────────┤ ├───────────────────────┤
│  RabbitMQ (业务事件)  │ │  S3/MinIO (文件存储)  │ │  Prometheus (指标)     │
│  Kafka (审计日志)     │ │  CDN (静态资源)       │ │  Jaeger (链路追踪)    │
│  Redis Pub/Sub (实时) │ │                       │ │  ELK (日志聚合)       │
└───────────────────────┘ └───────────────────────┘ └───────────────────────┘
```

### 1.2 微服务拆分

#### 核心服务
1. **API Gateway (api-gateway)**

   - 统一入口
   - 请求路由
   - 认证鉴权
   - 限流熔断
   - 响应缓存

2. **Tenant Service (tenant-service)**
   - 租户管理
   - 组织架构
   - 配额管理
   - 租户配置

3. **Auth Service (auth-service)**
   - 用户认证
   - Token管理
   - 单点登录(SSO)
   - 多因素认证

4. **User Service (user-service)**
   - 用户资料
   - 偏好设置
   - 用户组管理

5. **Permission Service (permission-service)**
   - 权限模型
   - 策略引擎
   - 权限缓存
   - 访问控制

6. **Document Service (document-service)**
   - 文档CRUD
   - Block管理
   - 版本控制
   - 模板系统

7. **Collaboration Service (collaboration-service)**
   - 实时同步
   - CRDT引擎
   - 冲突解决
   - 操作日志

8. **Database Service (database-service)**
   - 数据库管理
   - 视图系统
   - 计算引擎
   - 关系管理

9. **Workflow Service (workflow-service)**
   - 流程定义
   - 流程执行
   - 触发器
   - 补偿机制

10. **Search Service (search-service)**
    - 索引构建
    - 搜索查询
    - 权限过滤
    - 高亮显示

11. **Notification Service (notification-service)**
    - 通知管理
    - 推送服务
    - 邮件服务
    - 通知偏好

12. **Integration Service (integration-service)**
    - API管理
    - Webhook
    - 第三方集成
    - 连接器

13. **Audit Service (audit-service)**
    - 审计日志
    - 合规报告
    - 日志分析
    - 事件溯源

## 2. 技术选型

### 2.1 后端技术栈
```yaml
框架:

  - NestJS: 企业级Node.js框架
  - TypeORM: ORM框架
  - MikroORM: 高性能ORM

语言:
  - TypeScript 5.x
  - Node.js 20.x

数据库:
  - PostgreSQL 15+: 主数据库
  - MongoDB 7+: 文档存储
  - Redis 7+: 缓存和会话

搜索:
  - Elasticsearch 8+: 全文搜索
  - OpenSearch: 备选方案

消息队列:
  - RabbitMQ 3.12+: 业务事件
  - Kafka 3.x: 审计日志和事件溯源

实时通信:
  - Socket.io: WebSocket服务
  - Redis Adapter: Socket适配器

CRDT:
  - Yjs: CRDT实现
  - y-websocket: WebSocket传输

工作流:
  - Node-RED: 流程设计引擎
  -自定义执行引擎

监控:
  - Prometheus: 指标收集
  - Grafana: 可视化
  - Jaeger: 链路追踪
  - Winston: 日志框架

容器化:
  - Docker: 容器
  - Kubernetes: 编排
  - Helm: 包管理
```

### 2.2 前端技术栈
```yaml
框架:

  - React 18+: UI框架
  - Next.js 14+: SSR框架
  - MobX: 状态管理
  - React Query: 数据获取

UI组件:
  - Ant Design 5+: 企业组件库
  - @ant-design/pro-components: 高级组件
  - Framer Motion: 动画

编辑器:
  - Slate.js: 富文本编辑器
  - Yjs: CRDT集成
  - React Flow: 流程设计器

工具:
  - Vite: 构建工具
  - ESLint: 代码检查
  - Prettier: 代码格式化
  - TypeScript: 类型检查
```

## 3. 核心架构模式

### 3.1 多租户隔离策略

#### 数据隔离
```typescript
// 租户上下文
interface TenantContext {
  tenantId: string;
  organizationId?: string;
  userId: string;
  roles: string[];
  permissions: Permission[];
}

// 租户拦截器
@Injectable()
export class TenantInterceptor implements NestInterceptor {
  intercept(context: ExecutionContext, next: CallHandler): Observable<any> {
    const request = context.switchToHttp().getRequest();
    const tenantId = this.extractTenantId(request);
    
    // 设置租户上下文
    request.tenantContext = {
      tenantId,
      userId: request.user?.id,
    };
    
    // 设置租户SQL过滤器
    this.setTenantFilter(tenantId);
    
    return next.handle();
  }
  
  private setTenantFilter(tenantId: string) {
    // TypeORM QueryBuilder自动添加租户过滤
    QueryBuilder.prototype.where = function(condition) {
      condition = { ...condition, tenantId };
      return this.originalWhere(condition);
    };
  }
}

// 数据库行级安全
CREATE POLICY tenant_isolation ON documents
  USING (tenant_id = current_setting('app.current_tenant_id')::uuid);
```

#### 权限隔离
```typescript
// 权限装饰器
export const RequirePermissions = (...permissions: string[]) => 
  SetMetadata('permissions', permissions);

// 权限守卫
@Injectable()
export class PermissionGuard implements CanActivate {
  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest();
    const requiredPermissions = Reflect.getMetadata('permissions', context.getHandler());
    
    return this.permissionService.checkPermissions(
      request.user.id,
      requiredPermissions,
      request.tenantContext
    );
  }
}
```

### 3.2 事件驱动架构

```typescript
// 事件总线
@Injectable()
export class EventBusService {
  private rabbitMQ: AmqpConnection;
  private kafka: Kafka;
  
  // 发布业务事件 (RabbitMQ)
  async publish(event: DomainEvent) {
    await this.rabbitMQ.publish(event.type, event);
  }
  
  // 发布审计事件 (Kafka)
  async publishAudit(event: AuditEvent) {
    await this.kafka.send('audit-events', event);
  }
  
  // 订阅事件
  subscribe(pattern: string, handler: EventHandler) {
    this.rabbitMQ.createSubscriber(pattern, handler);
  }
}

// 领域事件
interface DomainEvent {
  id: string;
  type: string;
  tenantId: string;
  data: any;
  metadata: {
    timestamp: Date;
    userId: string;
    correlationId: string;
  };
}

// 事件处理器示例
@Injectable()
export class DocumentEventHandler {
  @EventPattern('document.created')
  async handleDocumentCreated(event: DomainEvent) {
    // 创建搜索索引
    await this.searchService.indexDocument(event.data);
    
    // 发送通知
    await this.notificationService.notify(event);
    
    // 记录审计日志
    await this.auditService.log(event);
  }
}
```

### 3.3 CQRS模式

```typescript
// 命令 (Command)
export class CreateDocumentCommand {
  constructor(
    public readonly tenantId: string,
    public readonly title: string,
    public readonly userId: string,
  ) {}
}

// 命令处理器
@Injectable()
export class CreateDocumentHandler implements ICommandHandler<CreateDocumentCommand> {
  async execute(command: CreateDocumentCommand): Promise<string> {
    const document = await this.documentRepository.create({
      tenantId: command.tenantId,
      title: command.title,
      createdBy: command.userId,
    });
    
    // 发布事件
    this.eventBus.publish(new DocumentCreatedEvent(document));
    
    return document.id;
  }
}

// 查询 (Query)
export class GetDocumentQuery {
  constructor(
    public readonly documentId: string,
    public readonly userId: string,
  ) {}
}

// 查询处理器
@Injectable()
export class GetDocumentHandler implements IQueryHandler<GetDocumentQuery> {
  async execute(query: GetDocumentQuery): Promise<DocumentDto> {
    // 从读库或缓存查询
    const document = await this.documentReadModel.findById(query.documentId);
    
    // 权限检查
    await this.permissionService.checkReadAccess(query.userId, document);
    
    return this.toDto(document);
  }
}
```

### 3.4 Saga模式 (工作流编排)

```typescript
// 工作流Saga
@Injectable()
export class WorkflowSaga {
  async execute(workflowId: string, triggerData: any) {
    const saga = new SagaCoordinator();
    
    // 定义步骤
    saga
      .step('validate')
        .invoke((data) => this.validateData(data))
        .onRollback((data) => this.cleanupValidation(data))
      
      .step('transform')
        .invoke((data) => this.transformData(data))
        .withCompensation('revertTransform', (data) => this.revertTransform(data))
      
      .step('persist')
        .invoke((data) => this.persistData(data))
        .withCompensation('deleteData', (data) => this.deleteData(data))
      
      .step('notify')
        .invoke((data) => this.sendNotification(data));
    
    return saga.execute(triggerData);
  }
}

// 补偿事务
interface CompensationAction {
  name: string;
  handler: (data: any) => Promise<void>;
  order: number;
}

@Injectable()
export class CompensationService {
  async executeCompensations(instanceId: string) {
    const instance = await this.getWorkflowInstance(instanceId);
    const compensations = this.getCompensationsInReverseOrder(instance);
    
    for (const compensation of compensations) {
      try {
        await compensation.handler(instance);
        await this.markCompensationComplete(instanceId, compensation.name);
      } catch (error) {
        await this.markCompensationFailed(instanceId, compensation.name, error);
      }
    }
  }
}
```

## 4. 实时协作架构

### 4.1 CRDT同步机制

```typescript
// Yjs文档管理
@Injectable()
export class DocumentCollaborationService {
  private docs = new Map<string, Doc>();
  
  // 创建文档
  createDocument(documentId: string): Doc {
    const doc = new Doc();
    doc.on('update', (update) => {
      // 广播更新
      this.broadcastUpdate(documentId, update);
      // 持久化
      this.persistUpdate(documentId, update);
    });
    
    this.docs.set(documentId, doc);
    return doc;
  }
  
  // 应用远程更新
  applyUpdate(documentId: string, update: Uint8Array) {
    const doc = this.docs.get(documentId);
    if (doc) {
      Y.applyUpdate(doc, update);
    }
  }
  
  // 获取文档状态
  getDocumentState(documentId: string): Uint8Array {
    const doc = this.docs.get(documentId);
    return Y.encodeStateAsUpdate(doc);
  }
}

// WebSocket网关
@WebSocketGateway({
  cors: { origin: '*' },
  transports: ['websocket'],
})
export class CollaborationGateway {
  @WebSocketServer()
  server: Server;
  
  @SubscribeMessage('document:join')
  async handleJoin(client: Socket, payload: { documentId: string }) {
    const room = `document:${payload.documentId}`;
    client.join(room);
    
    // 发送当前文档状态
    const state = await this.collabService.getDocumentState(payload.documentId);
    client.emit('document:state', { state });
    
    // 通知其他用户
    client.to(room).emit('user:joined', {
      userId: client.data.userId,
    });
  }
  
  @SubscribeMessage('document:update')
  async handleUpdate(client: Socket, payload: { documentId: string; update: Uint8Array }) {
    // 应用更新
    await this.collabService.applyUpdate(payload.documentId, payload.update);
    
    // 广播给其他用户
    client.to(`document:${payload.documentId}`).emit('document:update', {
      update: payload.update,
      userId: client.data.userId,
    });
  }
}
```

### 4.2 冲突解决策略

```typescript
// 操作转换 (OT) 或 CRDT
export enum ConflictResolution {
  // CRDT策略 (使用Yjs)
  CRDT = 'crdt',
  
  // 最后写入获胜
  LAST_WRITE_WINS = 'last_write_wins',
  
  // 自定义合并策略
  CUSTOM_MERGE = 'custom_merge',
}

// 自定义合并处理器
@Injectable()
export class ConflictResolver {
  async resolveConflict(
    block: Block,
    localChanges: Operation[],
    remoteChanges: Operation[]
  ): Promise<Block> {
    // 使用Yjs自动解决大部分冲突
    const crdtDoc = new Doc();
    const yBlock = crdtDoc.getMap('block');
    yBlock.set('content', block.content);
    
    // 应用远程更改
    remoteChanges.forEach(change => {
      this.applyCRDTChange(yBlock, change);
    });
    
    // Yjs会自动合并
    block.content = yBlock.get('content');
    
    return block;
  }
}
```

## 5. 搜索架构

### 5.1 索引策略

```typescript
// 索引管理器
@Injectable()
export class IndexManager {
  // 为租户创建索引
  async createTenantIndex(tenantId: string) {
    await this.elasticsearch.indices.create({
      index: `search_${tenantId}`,
      body: {
        mappings: {
          properties: {
            title: { type: 'text', analyzer: 'ik_max_word' },
            content: { type: 'text', analyzer: 'ik_max_word' },
            permissions: { type: 'keyword' },
            tags: { type: 'keyword' },
            createdAt: { type: 'date' },
            updatedAt: { type: 'date' },
          },
        },
        settings: {
          number_of_shards: 3,
          number_of_replicas: 1,
        },
      },
    });
  }
  
  // 增量索引
  async indexDocument(document: Document) {
    await this.elasticsearch.index({
      index: `search_${document.tenantId}`,
      id: document.id,
      body: {
        title: document.title,
        content: this.extractTextContent(document.content),
        permissions: this.buildPermissionQuery(document),
        tags: document.metadata.tags,
        createdAt: document.createdAt,
        updatedAt: document.updatedAt,
      },
    });
  }
  
  // 权限过滤查询
  async search(query: SearchQuery, userPermissions: string[]) {
    const result = await this.elasticsearch.search({
      index: `search_${query.tenantId}`,
      body: {
        query: {
          bool: {
            must: [
              { match: { content: query.query } },
            ],
            filter: [
              { terms: { permissions: userPermissions } },
            ],
          },
        },
        highlight: {
          fields: {
            title: {},
            content: {},
          },
        },
      },
    });
    
    return this.transformResults(result);
  }
}
```

### 5.2 索引一致性保证

```typescript
// 索引修复服务
@Injectable()
export class IndexRepairService {
  // 检测不一致
  async detectInconsistencies(tenantId: string) {
    const inconsistencies: Inconsistency[] = [];
    
    // 比较数据库和搜索索引
    const cursor = this.documentRepository.findByTenant(tenantId);
    for await (const document of cursor) {
      const indexed = await this.searchService.getIndexedDocument(document.id);
      
      if (!indexed || indexed.updatedAt < document.updatedAt) {
        inconsistencies.push({
          type: 'missing_or_stale',
          documentId: document.id,
          expected: document.updatedAt,
          actual: indexed?.updatedAt,
        });
      }
    }
    
    return inconsistencies;
  }
  
  // 修复索引
  async repairIndex(tenantId: string) {
    const inconsistencies = await this.detectInconsistencies(tenantId);
    
    for (const issue of inconsistencies) {
      if (issue.type === 'missing_or_stale') {
        const document = await this.documentRepository.findById(issue.documentId);
        await this.indexManager.indexDocument(document);
      }
    }
    
    return { repaired: inconsistencies.length };
  }
}
```

## 6. 工作流引擎架构

### 6.1 执行引擎

```typescript
// 工作流执行器
@Injectable()
export class WorkflowExecutor {
  async execute(workflowId: string, triggerData: any) {
    const workflow = await this.getWorkflow(workflowId);
    const instance = this.createInstance(workflow, triggerData);
    
    await this.executeNode(instance, workflow.nodes[0]);
    
    return instance;
  }
  
  private async executeNode(instance: WorkflowInstance, node: WorkflowNode) {
    // 检查超时
    if (this.isTimeout(instance)) {
      await this.handleTimeout(instance, node);
      return;
    }
    
    // 执行节点
    try {
      const result = await this.nodeExecutor.execute(node, instance);
      
      // 记录执行历史
      await this.recordExecution(instance, node, result);
      
      // 找到下一个节点
      const nextNodes = this.findNextNodes(instance.workflowId, node.id);
      
      // 执行下一个节点
      for (const nextNode of nextNodes) {
        await this.executeNode(instance, nextNode);
      }
    } catch (error) {
      await this.handleError(instance, node, error);
    }
  }
}

// 节点执行器
@Injectable()
export class NodeExecutor {
  async execute(node: WorkflowNode, context: WorkflowInstance): Promise<any> {
    switch (node.type) {
      case 'action':
        return this.executeAction(node, context);
      case 'condition':
        return this.executeCondition(node, context);
      case 'approval':
        return this.executeApproval(node, context);
      case 'apiCall':
        return this.executeApiCall(node, context);
      case 'script':
        return this.executeScript(node, context);
      case 'delay':
        return this.executeDelay(node, context);
      default:
        throw new Error(`Unknown node type: ${node.type}`);
    }
  }
  
  private async executeAction(node: WorkflowNode, context: WorkflowInstance) {
    const { type, target, data } = node.config.action;
    
    switch (type) {
      case 'create':
        return this.documentService.create(target, data);
      case 'update':
        return this.documentService.update(target, data);
      case 'delete':
        return this.documentService.delete(target);
    }
  }
  
  private async executeApiCall(node: WorkflowNode, context: WorkflowInstance) {
    const { url, method, headers, body, authentication } = node.config.apiCall;
    
    const response = await axios({
      method,
      url,
      headers: {
        ...headers,
        ...(await this.buildAuthHeaders(authentication)),
      },
      data: body,
    });
    
    return response.data;
  }
}
```

### 6.2 补偿机制

```typescript
// 补偿协调器
@Injectable()
export class CompensationCoordinator {
  async compensate(instanceId: string) {
    const instance = await this.getInstance(instanceId);
    const completedSteps = instance.executionHistory
      .filter(step => step.status === 'completed')
      .reverse();
    
    for (const step of completedSteps) {
      const compensation = this.findCompensation(step.nodeId);
      if (compensation) {
        try {
          await this.executeCompensation(compensation, instance, step);
          await this.markCompensated(instanceId, step.stepId);
        } catch (error) {
          await this.markCompensationFailed(instanceId, step.stepId, error);
        }
      }
    }
  }
}
```

## 7. 安全架构

### 7.1 认证与授权

```typescript
// JWT策略
@Injectable()
export class JwtStrategy extends PassportStrategy(Strategy) {
  constructor(private configService: ConfigService) {
    super({
      jwtFromRequest: ExtractJwt.fromAuthHeaderAsBearerToken(),
      ignoreExpiration: false,
      secretOrKey: configService.get('JWT_SECRET'),
    });
  }
  
  async validate(payload: JwtPayload): Promise<User> {
    return this.userService.findById(payload.sub);
  }
}

// API Key策略
@Injectable()
export class ApiKeyStrategy extends PassportStrategy(Strategy, 'api-key') {
  constructor(private apiKeyService: ApiKeyService) {
    super({
      apiKeyField: 'x-api-key',
    });
  }
  
  async validate(apiKey: string): Promise<ApiClient> {
    const client = await this.apiKeyService.validateApiKey(apiKey);
    if (!client) {
      throw new UnauthorizedException('Invalid API key');
    }
    return client;
  }
}
```

### 7.2 数据加密

```typescript
// 加密服务
@Injectable()
export class EncryptionService {
  private algorithm = 'aes-256-gcm';
  
  encrypt(text: string, key: string): { encrypted: string; iv: string; tag: string } {
    const iv = crypto.randomBytes(16);
    const cipher = crypto.createCipheriv(this.algorithm, key, iv);
    
    let encrypted = cipher.update(text, 'utf8', 'hex');
    encrypted += cipher.final('hex');
    
    const tag = cipher.getAuthTag();
    
    return {
      encrypted,
      iv: iv.toString('hex'),
      tag: tag.toString('hex'),
    };
  }
  
  decrypt(encrypted: string, key: string, iv: string, tag: string): string {
    const decipher = crypto.createDecipheriv(
      this.algorithm,
      key,
      Buffer.from(iv, 'hex')
    );
    decipher.setAuthTag(Buffer.from(tag, 'hex'));
    
    let decrypted = decipher.update(encrypted, 'hex', 'utf8');
    decrypted += decipher.final('utf8');
    
    return decrypted;
  }
}
```

## 8. 可观测性

### 8.1 链路追踪

```typescript
// Jaeger集成
@Injectable()
export class TracingService {
  private tracer: Tracer;
  
  constructor() {
    this.tracer = initTracer({
      serviceName: 'collabflow',
      sampler: {
        type: 'probabilistic',
        param: 0.1,
      },
      reporter: {
        agentHost: process.env.JAEGER_HOST,
        agentPort: 6831,
      },
    });
  }
  
  startSpan(name: string): Span {
    return this.tracer.startSpan(name);
  }
  
  async traceAsync<T>(name: string, fn: () => Promise<T>): Promise<T> {
    const span = this.startSpan(name);
    try {
      const result = await fn();
      span.finish();
      return result;
    } catch (error) {
      span.setTag('error', true);
      span.log({ error: error.message });
      span.finish();
      throw error;
    }
  }
}
```

### 8.2 指标监控

```typescript
// Prometheus指标
@Injectable()
export class MetricsService {
  private httpRequestDuration = new Histogram({
    name: 'http_request_duration_seconds',
    help: 'Duration of HTTP requests in seconds',
    labelNames: ['method', 'route', 'status_code'],
  });
  
  private activeConnections = new Gauge({
    name: 'active_websocket_connections',
    help: 'Number of active WebSocket connections',
  });
  
  recordHttpRequest(method: string, route: string, statusCode: number, duration: number) {
    this.httpRequestDuration
      .labels(method, route, statusCode)
      .observe(duration / 1000);
  }
  
  updateActiveConnections(count: number) {
    this.activeConnections.set(count);
  }
}
```

### 8.3 日志聚合

```typescript
// 结构化日志
@Injectable()
export class LoggerService {
  private logger: winston.Logger;
  
  constructor() {
    this.logger = winston.createLogger({
      format: winston.format.combine(
        winston.format.timestamp(),
        winston.format.json(),
        winston.format.errors({ stack: true })
      ),
      transports: [
        new winston.transports.File({ filename: 'error.log', level: 'error' }),
        new winston.transports.File({ filename: 'combined.log' }),
      ],
    });
  }
  
  log(message: string, meta?: any) {
    this.logger.info(message, {
      ...meta,
      timestamp: new Date().toISOString(),
      service: 'collabflow',
    });
  }
}
```

## 9. 部署架构

### 9.1 Kubernetes部署

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: collabflow-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: collabflow-api
  template:
    metadata:
      labels:
        app: collabflow-api
    spec:
      containers:

      - name: api
        image: collabflow/api:latest
        ports:

        - containerPort: 3000
        env:

        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 3000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 3000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: collabflow-api
spec:
  selector:
    app: collabflow-api
  ports:

  - protocol: TCP
    port: 80
    targetPort: 3000
  type: LoadBalancer
```

### 9.2 水平扩展

```yaml
# HorizontalPodAutoscaler
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: collabflow-api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: collabflow-api
  minReplicas: 3
  maxReplicas: 10
  metrics:

  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70

  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

---

**文档版本**: 1.0  
**最后更新**: 2025-01-21  
**维护者**: CollabFlow Team

