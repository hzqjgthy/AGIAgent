import { Injectable, Logger, ForbiddenException } from '@nestjs/common';
import { Redis } from 'ioredis';

/**
 * 权限类型
 */
export enum PermissionType {
  READ = 'read',
  WRITE = 'write',
  DELETE = 'delete',
  ADMIN = 'admin',
  SHARE = 'share',
  COMMENT = 'comment',
}

/**
 * 资源类型
 */
export enum ResourceType {
  DOCUMENT = 'document',
  BLOCK = 'block',
  DATABASE = 'database',
  DATABASE_VIEW = 'database_view',
  DATABASE_FIELD = 'database_field',
  WORKFLOW = 'workflow',
  ORGANIZATION = 'organization',
  ATTACHMENT = 'attachment',
}

/**
 * 权限主体
 */
export interface Principal {
  type: 'user' | 'role' | 'group' | 'public';
  id: string;
}

/**
 * 权限策略
 */
export interface PermissionPolicy {
  id: string;
  tenantId: string;
  resourceType: ResourceType;
  resourceId: string;
  permissions: Record<string, PermissionType[]>;
  inheritance: {
    enabled: boolean;
    parentResource?: {
      type: ResourceType;
      id: string;
    };
  };
  constraints?: {
    timeRange?: {
      start: Date;
      end: Date;
    };
    ipWhitelist?: string[];
    conditions?: Record<string, any>;
  };
}

/**
 * 访问请求
 */
export interface AccessRequest {
  tenantId: string;
  userId: string;
  resourceType: ResourceType;
  resourceId: string;
  requiredPermissions: PermissionType[];
  context?: {
    organizationId?: string;
    projectId?: string;
    ipAddress?: string;
    userAgent?: string;
  };
}

/**
 * 访问决策
 */
export interface AccessDecision {
  allowed: boolean;
  deniedPermissions?: PermissionType[];
  reason?: string;
  matchedPolicies?: PermissionPolicy[];
}

/**
 * 权限缓存条目
 */
interface PermissionCacheEntry {
  decision: AccessDecision;
  timestamp: number;
  ttl: number;
}

/**
 * 权限服务
 * 提供细粒度的访问控制和权限管理
 */
@Injectable()
export class PermissionService {
  private readonly logger = new Logger(PermissionService.name);
  private redis: Redis;
  
  // 权限缓存
  private readonly cacheEnabled = true;
  private readonly defaultCacheTTL = 300; // 5分钟

  constructor() {
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
  }

  /**
   * 检查访问权限
   * 这是核心的权限验证方法
   */
  async checkAccess(request: AccessRequest): Promise<AccessDecision> {
    try {
      // 1. 检查缓存
      if (this.cacheEnabled) {
        const cached = await this.getCachedDecision(request);
        if (cached) {
          this.logger.debug(`Cache hit for access check: ${request.resourceType}/${request.resourceId}`);
          return cached;
        }
      }

      // 2. 获取用户角色和组成员资格
      const userPrincipals = await this.getUserPrincipals(request.userId, request.tenantId);

      // 3. 获取资源权限策略
      const policies = await this.getResourcePolicies(
        request.tenantId,
        request.resourceType,
        request.resourceId
      );

      // 4. 检查继承权限
      if (policies.some(p => p.inheritance.enabled)) {
        const inheritedPolicies = await this.getInheritedPolicies(request, policies);
        policies.push(...inheritedPolicies);
      }

      // 5. 评估权限
      const decision = await this.evaluatePolicies(request, userPrincipals, policies);

      // 6. 应用约束条件
      const finalDecision = await this.applyConstraints(request, decision);

      // 7. 缓存决策结果
      if (this.cacheEnabled && finalDecision.allowed) {
        await this.cacheDecision(request, finalDecision);
      }

      return finalDecision;
    } catch (error) {
      this.logger.error('Error checking access permissions', error);
      
      // 失败时拒绝访问（安全优先原则）
      return {
        allowed: false,
        reason: 'Error checking permissions',
      };
    }
  }

  /**
   * 批量检查访问权限
   */
  async batchCheckAccess(requests: AccessRequest[]): Promise<AccessDecision[]> {
    const decisions = await Promise.all(
      requests.map(req => this.checkAccess(req))
    );
    
    return decisions;
  }

  /**
   * 授权
   */
  async grantPermissions(policy: PermissionPolicy): Promise<void> {
    // 1. 验证策略有效性
    await this.validatePolicy(policy);

    // 2. 保存到数据库
    await this.savePolicy(policy);

    // 3. 清除相关缓存
    await this.invalidatePolicyCache(policy);

    // 4. 发布权限变更事件
    await this.publishPermissionChange('granted', policy);

    this.logger.log(`Permissions granted for ${policy.resourceType}/${policy.resourceId}`);
  }

  /**
   * 撤销权限
   */
  async revokePermissions(
    tenantId: string,
    resourceType: ResourceType,
    resourceId: string,
    principals: Principal[],
    permissions: PermissionType[]
  ): Promise<void> {
    // 1. 获取现有策略
    const policies = await this.getResourcePolicies(tenantId, resourceType, resourceId);

    // 2. 更新策略
    for (const policy of policies) {
      for (const principal of principals) {
        const key = `${principal.type}:${principal.id}`;
        if (policy.permissions[key]) {
          policy.permissions[key] = policy.permissions[key].filter(
            p => !permissions.includes(p)
          );
          
          // 如果没有权限了，删除该条目
          if (policy.permissions[key].length === 0) {
            delete policy.permissions[key];
          }
        }
      }
    }

    // 3. 保存更新后的策略
    for (const policy of policies) {
      await this.savePolicy(policy);
    }

    // 4. 清除缓存
    for (const policy of policies) {
      await this.invalidatePolicyCache(policy);
    }

    // 5. 发布事件
    await this.publishPermissionChange('revoked', policies[0]);

    this.logger.log(`Permissions revoked for ${resourceType}/${resourceId}`);
  }

  /**
   * 获取用户在资源上的有效权限
   */
  async getUserPermissions(
    tenantId: string,
    userId: string,
    resourceType: ResourceType,
    resourceId: string
  ): Promise<PermissionType[]> {
    const request: AccessRequest = {
      tenantId,
      userId,
      resourceType,
      resourceId,
      requiredPermissions: Object.values(PermissionType),
    };

    const decision = await this.checkAccess(request);

    return decision.allowed ? request.requiredPermissions : [];
  }

  /**
   * 批量获取权限
   */
  async batchGetUserPermissions(
    tenantId: string,
    userId: string,
    resources: Array<{ type: ResourceType; id: string }>
  ): Promise<Array<{ type: ResourceType; id: string; permissions: PermissionType[] }>> {
    const results = await Promise.all(
      resources.map(async resource => ({
        type: resource.type,
        id: resource.id,
        permissions: await this.getUserPermissions(
          tenantId,
          userId,
          resource.type,
          resource.id
        ),
      }))
    );

    return results;
  }

  /**
   * 获取资源的所有权限策略
   */
  async getResourcePolicies(
    tenantId: string,
    resourceType: ResourceType,
    resourceId: string
  ): Promise<PermissionPolicy[]> {
    // 从数据库查询
    // 这里简化处理
    return [];
  }

  /**
   * 复制权限策略
   */
  async copyPermissions(
    fromResource: { type: ResourceType; id: string },
    toResource: { type: ResourceType; id: string },
    tenantId: string
  ): Promise<void> {
    const policies = await this.getResourcePolicies(
      tenantId,
      fromResource.type,
      fromResource.id
    );

    for (const policy of policies) {
      const newPolicy: PermissionPolicy = {
        ...policy,
        id: this.generatePolicyId(),
        resourceType: toResource.type,
        resourceId: toResource.id,
      };

      await this.savePolicy(newPolicy);
    }

    this.logger.log(
      `Permissions copied from ${fromResource.type}/${fromResource.id} to ${toResource.type}/${toResource.id}`
    );
  }

  /**
   * 设置权限继承
   */
  async setInheritance(
    tenantId: string,
    resourceType: ResourceType,
    resourceId: string,
    parentResource: { type: ResourceType; id: string } | null
  ): Promise<void> {
    const policies = await this.getResourcePolicies(tenantId, resourceType, resourceId);

    for (const policy of policies) {
      policy.inheritance.enabled = parentResource !== null;
      policy.inheritance.parentResource = parentResource || undefined;

      await this.savePolicy(policy);
      await this.invalidatePolicyCache(policy);
    }
  }

  /**
   * 获取用户主体
   */
  private async getUserPrincipals(
    userId: string,
    tenantId: string
  ): Promise<Principal[]> {
    const principals: Principal[] = [
      { type: 'user', id: userId },
    ];

    // 获取用户角色
    const roles = await this.getUserRoles(userId, tenantId);
    for (const role of roles) {
      principals.push({ type: 'role', id: role });
    }

    // 获取用户组
    const groups = await this.getUserGroups(userId, tenantId);
    for (const group of groups) {
      principals.push({ type: 'group', id: group });
    }

    return principals;
  }

  /**
   * 获取用户角色
   */
  private async getUserRoles(userId: string, tenantId: string): Promise<string[]> {
    // 从数据库或缓存获取
    return ['member'];
  }

  /**
   * 获取用户组
   */
  private async getUserGroups(userId: string, tenantId: string): Promise<string[]> {
    // 从数据库或缓存获取
    return [];
  }

  /**
   * 获取继承的策略
   */
  private async getInheritedPolicies(
    request: AccessRequest,
    currentPolicies: PermissionPolicy[]
  ): Promise<PermissionPolicy[]> {
    const inherited: PermissionPolicy[] = [];

    for (const policy of currentPolicies) {
      if (policy.inheritance.enabled && policy.inheritance.parentResource) {
        const parentPolicies = await this.getResourcePolicies(
          request.tenantId,
          policy.inheritance.parentResource.type,
          policy.inheritance.parentResource.id
        );

        // 递归获取继承的策略
        const deeperInherited = await this.getInheritedPolicies(
          {
            ...request,
            resourceType: policy.inheritance.parentResource.type,
            resourceId: policy.inheritance.parentResource.id,
          },
          parentPolicies
        );

        inherited.push(...parentPolicies, ...deeperInherited);
      }
    }

    return inherited;
  }

  /**
   * 评估策略
   */
  private async evaluatePolicies(
    request: AccessRequest,
    principals: Principal[],
    policies: PermissionPolicy[]
  ): Promise<AccessDecision> {
    const grantedPermissions = new Set<PermissionType>();

    // 检查每个主体在每个策略中的权限
    for (const principal of principals) {
      for (const policy of policies) {
        const key = `${principal.type}:${principal.id}`;
        
        if (policy.permissions[key]) {
          for (const permission of policy.permissions[key]) {
            grantedPermissions.add(permission);
          }
        }

        // 检查公共权限
        if (policy.permissions['public:*']) {
          for (const permission of policy.permissions['public:*']) {
            grantedPermissions.add(permission);
          }
        }
      }
    }

    // 检查是否满足所有所需权限
    const deniedPermissions = request.requiredPermissions.filter(
      p => !grantedPermissions.has(p)
    );

    const decision: AccessDecision = {
      allowed: deniedPermissions.length === 0,
      deniedPermissions: deniedPermissions.length > 0 ? deniedPermissions : undefined,
      reason: deniedPermissions.length > 0 
        ? 'Missing required permissions' 
        : undefined,
    };

    return decision;
  }

  /**
   * 应用约束条件
   */
  private async applyConstraints(
    request: AccessRequest,
    decision: AccessDecision
  ): Promise<AccessDecision> {
    if (!decision.allowed) {
      return decision;
    }

    // 应用时间约束
    const policies = await this.getResourcePolicies(
      request.tenantId,
      request.resourceType,
      request.resourceId
    );

    for (const policy of policies) {
      if (policy.constraints?.timeRange) {
        const now = new Date();
        if (
          now < policy.constraints.timeRange.start ||
          now > policy.constraints.timeRange.end
        ) {
          return {
            allowed: false,
            reason: 'Access not allowed at this time',
          };
        }
      }

      // 应用IP白名单
      if (policy.constraints?.ipWhitelist && request.context?.ipAddress) {
        if (!policy.constraints.ipWhitelist.includes(request.context.ipAddress)) {
          return {
            allowed: false,
            reason: 'IP address not in whitelist',
          };
        }
      }

      // 应用自定义条件
      if (policy.constraints?.conditions) {
        const meetsConditions = await this.evaluateConditions(
          policy.constraints.conditions,
          request
        );

        if (!meetsConditions) {
          return {
            allowed: false,
            reason: 'Constraints not met',
          };
        }
      }
    }

    return decision;
  }

  /**
   * 评估条件
   */
  private async evaluateConditions(
    conditions: Record<string, any>,
    request: AccessRequest
  ): Promise<boolean> {
    // 评估自定义条件表达式
    // 这里简化处理，实际应该使用规则引擎
    return true;
  }

  /**
   * 验证策略
   */
  private async validatePolicy(policy: PermissionPolicy): Promise<void> {
    // 验证策略的有效性
    if (!policy.tenantId || !policy.resourceType || !policy.resourceId) {
      throw new Error('Invalid policy: missing required fields');
    }

    // 验证权限值
    const validPermissions = Object.values(PermissionType);
    for (const key in policy.permissions) {
      for (const permission of policy.permissions[key]) {
        if (!validPermissions.includes(permission)) {
          throw new Error(`Invalid permission: ${permission}`);
        }
      }
    }
  }

  /**
   * 保存策略
   */
  private async savePolicy(policy: PermissionPolicy): Promise<void> {
    // 保存到数据库
    this.logger.debug(`Saving policy: ${policy.id}`);
  }

  /**
   * 缓存决策
   */
  private async cacheDecision(
    request: AccessRequest,
    decision: AccessDecision
  ): Promise<void> {
    const key = this.generateCacheKey(request);
    const entry: PermissionCacheEntry = {
      decision,
      timestamp: Date.now(),
      ttl: this.defaultCacheTTL,
    };

    await this.redis.setex(
      key,
      this.defaultCacheTTL,
      JSON.stringify(entry)
    );
  }

  /**
   * 获取缓存的决策
   */
  private async getCachedDecision(
    request: AccessRequest
  ): Promise<AccessDecision | null> {
    const key = this.generateCacheKey(request);
    const cached = await this.redis.get(key);

    if (!cached) {
      return null;
    }

    const entry: PermissionCacheEntry = JSON.parse(cached);
    return entry.decision;
  }

  /**
   * 使策略缓存失效
   */
  private async invalidatePolicyCache(policy: PermissionPolicy): Promise<void> {
    // 删除所有相关的缓存条目
    const pattern = `permission:${policy.tenantId}:${policy.resourceType}:${policy.resourceId}:*`;
    
    const keys = await this.redis.keys(pattern);
    if (keys.length > 0) {
      await this.redis.del(...keys);
    }
  }

  /**
   * 生成缓存键
   */
  private generateCacheKey(request: AccessRequest): string {
    return `permission:${request.tenantId}:${request.resourceType}:${request.resourceId}:${request.userId}`;
  }

  /**
   * 发布权限变更事件
   */
  private async publishPermissionChange(
    action: 'granted' | 'revoked',
    policy: PermissionPolicy
  ): Promise<void> {
    const event = {
      type: 'permission.changed',
      action,
      tenantId: policy.tenantId,
      resourceType: policy.resourceType,
      resourceId: policy.resourceId,
      timestamp: new Date(),
    };

    // 发布到消息总线
    this.logger.debug(`Publishing permission change event: ${JSON.stringify(event)}`);
  }

  /**
   * 生成策略ID
   */
  private generatePolicyId(): string {
    return `policy_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
}