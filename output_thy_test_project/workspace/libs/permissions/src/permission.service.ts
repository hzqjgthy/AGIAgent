import { Injectable, ForbiddenException } from '@nestjs/common';
import { Redis } from 'ioredis';

/**
 * 权限接口定义
 */
export interface Permission {
  id: string;
  resource: string;
  action: string;
  scope: PermissionScope;
}

export interface PermissionScope {
  type: 'all' | 'organization' | 'specific';
  organizationIds?: string[];
  resourceIds?: string[];
}

export interface PermissionPolicy {
  id: string;
  tenantId: string;
  name: string;
  effect: 'allow' | 'deny';
  resources: string[];
  actions: string[];
  conditions: PolicyCondition[];
  priority: number;
}

export interface PolicyCondition {
  type: 'attribute' | 'role' | 'group' | 'time' | 'custom';
  key: string;
  operator: string;
  value: any;
}

/**
 * 权限上下文
 */
export interface PermissionContext {
  tenantId: string;
  userId: string;
  organizationId?: string;
  roles: string[];
  groups: string[];
  attributes: Record<string, any>;
}

/**
 * 权限检查结果
 */
export interface PermissionCheckResult {
  allowed: boolean;
  reason?: string;
  matchedPolicies?: PermissionPolicy[];
}

/**
 * 权限服务
 * 实现RBAC + ABAC混合权限模型
 */
@Injectable()
export class PermissionService {
  private redis: Redis;
  private permissionCache = new Map<string, PermissionCheckResult>();
  private policyCache = new Map<string, PermissionPolicy[]>();
  
  constructor() {
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
  }

  /**
   * 检查用户是否具有指定权限
   */
  async checkPermission(
    context: PermissionContext,
    resource: string,
    action: string,
    resourceId?: string
  ): Promise<PermissionCheckResult> {
    // 1. 构建缓存键
    const cacheKey = this.buildCacheKey(context, resource, action, resourceId);
    
    // 2. 检查本地缓存
    const cached = this.permissionCache.get(cacheKey);
    if (cached) {
      return cached;
    }

    // 3. 检查Redis缓存
    const redisCached = await this.getFromRedis(cacheKey);
    if (redisCached) {
      this.permissionCache.set(cacheKey, redisCached);
      return redisCached;
    }

    // 4. 加载并应用策略
    const policies = await this.loadPolicies(context.tenantId);
    const result = await this.evaluatePolicies(
      context,
      policies,
      resource,
      action,
      resourceId
    );

    // 5. 缓存结果
    await this.setToRedis(cacheKey, result, 300); // 5分钟缓存
    this.permissionCache.set(cacheKey, result);

    return result;
  }

  /**
   * 批量检查权限
   */
  async checkPermissions(
    context: PermissionContext,
    permissions: Array<{ resource: string; action: string; resourceId?: string }>
  ): Promise<Map<string, PermissionCheckResult>> {
    const results = new Map<string, PermissionCheckResult>();
    
    for (const perm of permissions) {
      const key = `${perm.resource}:${perm.action}:${perm.resourceId || '*'}`;
      const result = await this.checkPermission(
        context,
        perm.resource,
        perm.action,
        perm.resourceId
      );
      results.set(key, result);
    }
    
    return results;
  }

  /**
   * 评估权限策略
   */
  private async evaluatePolicies(
    context: PermissionContext,
    policies: PermissionPolicy[],
    resource: string,
    action: string,
    resourceId?: string
  ): Promise<PermissionCheckResult> {
    // 按优先级排序
    const sortedPolicies = policies.sort((a, b) => b.priority - a.priority);
    
    const matchedPolicies: PermissionPolicy[] = [];
    let denied = false;

    for (const policy of sortedPolicies) {
      // 检查资源和操作是否匹配
      if (!this.matchesResource(policy.resources, resource)) {
        continue;
      }
      if (!this.matchesAction(policy.actions, action)) {
        continue;
      }

      // 检查条件是否满足
      if (await this.evaluateConditions(policy.conditions, context, resourceId)) {
        matchedPolicies.push(policy);
        
        // Deny优先级最高
        if (policy.effect === 'deny') {
          denied = true;
          break;
        }
      }
    }

    // 如果没有显式deny且有allow策略，则允许
    const allowed = !denied && matchedPolicies.some(p => p.effect === 'allow');

    return {
      allowed,
      reason: allowed ? 'Permission granted by policy' : 'Permission denied',
      matchedPolicies,
    };
  }

  /**
   * 评估策略条件
   */
  private async evaluateConditions(
    conditions: PolicyCondition[],
    context: PermissionContext,
    resourceId?: string
  ): Promise<boolean> {
    if (conditions.length === 0) {
      return true;
    }

    for (const condition of conditions) {
      let satisfied = false;

      switch (condition.type) {
        case 'role':
          satisfied = context.roles.includes(condition.value);
          break;

        case 'group':
          satisfied = context.groups.includes(condition.value);
          break;

        case 'attribute':
          satisfied = this.evaluateAttribute(
            context.attributes[condition.key],
            condition.operator,
            condition.value
          );
          break;

        case 'time':
          satisfied = this.evaluateTimeCondition(condition);
          break;

        case 'custom':
          // 自定义条件评估逻辑
          satisfied = await this.evaluateCustomCondition(condition, context, resourceId);
          break;
      }

      if (!satisfied) {
        return false;
      }
    }

    return true;
  }

  /**
   * 评估属性条件
   */
  private evaluateAttribute(
    actual: any,
    operator: string,
    expected: any
  ): boolean {
    switch (operator) {
      case 'eq':
        return actual === expected;
      case 'ne':
        return actual !== expected;
      case 'in':
        return Array.isArray(expected) && expected.includes(actual);
      case 'contains':
        return Array.isArray(actual) && actual.includes(expected);
      case 'gt':
        return actual > expected;
      case 'gte':
        return actual >= expected;
      case 'lt':
        return actual < expected;
      case 'lte':
        return actual <= expected;
      default:
        return false;
    }
  }

  /**
   * 评估时间条件
   */
  private evaluateTimeCondition(condition: PolicyCondition): boolean {
    const now = new Date();
    const value = condition.value;

    switch (condition.key) {
      case 'hour':
        return now.getHours() === value;
      case 'dayOfWeek':
        return now.getDay() === value;
      case 'dateRange':
        const start = new Date(value.start);
        const end = new Date(value.end);
        return now >= start && now <= end;
      default:
        return false;
    }
  }

  /**
   * 评估自定义条件
   */
  private async evaluateCustomCondition(
    condition: PolicyCondition,
    context: PermissionContext,
    resourceId?: string
  ): Promise<boolean> {
    // 这里可以实现更复杂的自定义条件逻辑
    // 例如检查资源所有权、组织层级等
    
    switch (condition.key) {
      case 'isOwner':
        if (!resourceId) return false;
        return await this.checkResourceOwnership(context.userId, resourceId);
      
      case 'isInOrganization':
        return context.organizationId === condition.value;
      
      default:
        return false;
    }
  }

  /**
   * 检查资源所有权
   */
  private async checkResourceOwnership(userId: string, resourceId: string): Promise<boolean> {
    // 从数据库查询资源所有者
    // 这里简化处理，实际应该从相应的Repository查询
    return true;
  }

  /**
   * 匹配资源
   */
  private matchesResource(patterns: string[], resource: string): boolean {
    return patterns.some(pattern => {
      if (pattern === '*') return true;
      if (pattern.endsWith('*')) {
        const prefix = pattern.slice(0, -1);
        return resource.startsWith(prefix);
      }
      return pattern === resource;
    });
  }

  /**
   * 匹配操作
   */
  private matchesActions(patterns: string[], action: string): boolean {
    return patterns.includes(action) || patterns.includes('*');
  }

  /**
   * 加载租户的策略
   */
  private async loadPolicies(tenantId: string): Promise<PermissionPolicy[]> {
    // 检查策略缓存
    const cached = this.policyCache.get(tenantId);
    if (cached) {
      return cached;
    }

    // 从数据库加载策略
    // 这里简化处理，实际应该从PolicyRepository查询
    const policies: PermissionPolicy[] = [];
    
    // 缓存策略
    this.policyCache.set(tenantId, policies);
    return policies;
  }

  /**
   * 创建权限策略
   */
  async createPolicy(policy: PermissionPolicy): Promise<PermissionPolicy> {
    // 保存到数据库
    // 清除缓存
    this.policyCache.delete(policy.tenantId);
    return policy;
  }

  /**
   * 更新权限策略
   */
  async updatePolicy(policyId: string, updates: Partial<PermissionPolicy>): Promise<PermissionPolicy> {
    // 更新数据库
    // 清除缓存
    this.clearAllCache();
    return {} as PermissionPolicy;
  }

  /**
   * 删除权限策略
   */
  async deletePolicy(policyId: string): Promise<void> {
    // 从数据库删除
    // 清除缓存
    this.clearAllCache();
  }

  /**
   * 构建缓存键
   */
  private buildCacheKey(
    context: PermissionContext,
    resource: string,
    action: string,
    resourceId?: string
  ): string {
    return `perm:${context.tenantId}:${context.userId}:${resource}:${action}:${resourceId || '*'}`;
  }

  /**
   * 从Redis获取缓存
   */
  private async getFromRedis(key: string): Promise<PermissionCheckResult | null> {
    const data = await this.redis.get(key);
    return data ? JSON.parse(data) : null;
  }

  /**
   * 设置Redis缓存
   */
  private async setToRedis(key: string, value: PermissionCheckResult, ttl: number): Promise<void> {
    await this.redis.setex(key, ttl, JSON.stringify(value));
  }

  /**
   * 清除所有缓存
   */
  private clearAllCache(): void {
    this.permissionCache.clear();
    this.policyCache.clear();
  }

  /**
   * 使缓存失效
   */
  async invalidateCache(context: PermissionContext): Promise<void> {
    const pattern = `perm:${context.tenantId}:${context.userId}:*`;
    const keys = await this.redis.keys(pattern);
    if (keys.length > 0) {
      await this.redis.del(...keys);
    }
  }
}

/**
 * 权限守卫装饰器
 */
export const RequirePermissions = (...permissions: string[]) => {
  return (target: any, propertyKey: string, descriptor: PropertyDescriptor) => {
    Reflect.defineMetadata('permissions', permissions, descriptor.value);
    return descriptor;
  };
};

/**
 * 权限检查装饰器
 */
export const CheckPermission = (resource: string, action: string) => {
  return (target: any, propertyKey: string, descriptor: PropertyDescriptor) => {
    const originalMethod = descriptor.value;
    
    descriptor.value = async function (...args: any[]) {
      const permissionService = this.permissionService as PermissionService;
      const context = this.context as PermissionContext;
      
      const result = await permissionService.checkPermission(context, resource, action);
      
      if (!result.allowed) {
        throw new ForbiddenException(result.reason || 'Permission denied');
      }
      
      return originalMethod.apply(this, args);
    };
    
    return descriptor;
  };
};