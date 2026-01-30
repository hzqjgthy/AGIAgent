import { Injectable, Logger } from '@nestjs/common';
import { InjectRedis } from '@nestjs-modules/ioredis';
import Redis from 'ioredis';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { Permission } from '@shared/entities/audit.entity';
import { Role, UserRole } from '@shared/entities/user.entity';
import { OrganizationMember } from '@shared/entities/tenant.entity';

/**
 * 权限级别枚举
 */
export enum PermissionLevel {
  NONE = 'none',
  READ = 'read',
  COMMENT = 'comment',
  EDIT = 'edit',
  ADMIN = 'admin',
  OWNER = 'owner',
}

/**
 * 资源类型枚举
 */
export enum ResourceType {
  DOCUMENT = 'document',
  BLOCK = 'block',
  DATABASE = 'database',
  FIELD = 'field',
  WORKFLOW = 'workflow',
  WORKSPACE = 'workspace',
}

/**
 * 权限检查结果
 */
interface PermissionCheckResult {
  allowed: boolean;
  level: PermissionLevel;
  inherited?: boolean;
  source?: string; // 权限来源：direct, role, organization
}

/**
 * 权限缓存项
 */
interface PermissionCacheItem {
  level: PermissionLevel;
  restrictions: any;
  expiresAt: number;
}

/**
 * 权限服务
 * 
 * 功能：
 * - 细粒度权限控制（页面、Block、数据库字段级别）
 * - 权限继承（从父资源继承）
 * - 角色权限管理
 * - 权限缓存（高性能）
 * - 权限裁剪（用于搜索结果）
 * - 批量权限检查
 * - 临时权限授予
 */
@Injectable()
export class PermissionService {
  private readonly logger = new Logger(PermissionService.name);
  
  // 权限缓存 TTL（秒）
  private readonly CACHE_TTL = 300;
  
  // 权限前缀
  private readonly PERMISSION_PREFIX = 'permission:';
  
  // 角色权限前缀
  private readonly ROLE_PERMISSIONS_PREFIX = 'role_permissions:';

  constructor(
    @InjectRedis() private readonly redis: Redis,
    @InjectRepository(Permission)
    private readonly permissionRepository: Repository<Permission>,
    @InjectRepository(Role)
    private readonly roleRepository: Repository<Role>,
    @InjectRepository(UserRole)
    private readonly userRoleRepository: Repository<UserRole>,
    @InjectRepository(OrganizationMember)
    private readonly organizationMemberRepository: Repository<OrganizationMember>,
  ) {}

  /**
   * 检查用户是否有权限访问资源
   */
  async checkPermission(
    tenantId: string,
    userId: string,
    resourceType: ResourceType,
    resourceId: string,
    requiredLevel: PermissionLevel,
  ): Promise<PermissionCheckResult> {
    // 1. 检查缓存
    const cached = await this.getCachedPermission(userId, resourceType, resourceId);
    if (cached) {
      return {
        allowed: this.comparePermissionLevels(cached.level, requiredLevel) >= 0,
        level: cached.level,
        inherited: false,
        source: 'cache',
      };
    }

    // 2. 获取用户所有权限（直接权限 + 角色权限 + 组织权限）
    const userPermissions = await this.getUserPermissions(tenantId, userId, resourceType, resourceId);

    // 3. 合并权限（取最高级别）
    const maxLevel = this.mergePermissions(userPermissions);

    // 4. 检查限制条件
    const restrictions = await this.getPermissionRestrictions(userId, resourceType, resourceId);
    const allowed = this.checkRestrictions(maxLevel, requiredLevel, restrictions);

    // 5. 缓存结果
    await this.setCachedPermission(userId, resourceType, resourceId, maxLevel, restrictions);

    return {
      allowed,
      level: maxLevel,
      inherited: userPermissions.some(p => p.inherited),
      source: userPermissions.find(p => p.level === maxLevel)?.source,
    };
  }

  /**
   * 批量检查权限
   */
  async checkPermissions(
    tenantId: string,
    userId: string,
    resources: Array<{
      type: ResourceType;
      id: string;
      requiredLevel: PermissionLevel;
    }>,
  ): Promise<Map<string, PermissionCheckResult>> {
    const results = new Map<string, PermissionCheckResult>();

    // 批量获取缓存
    const cacheKeys = resources.map(
      r => this.getPermissionCacheKey(userId, r.type, r.id)
    );
    const cachedValues = await this.redis.mget(cacheKeys);

    // 处理缓存命中的资源
    const uncachedResources: Array<{
      type: ResourceType;
      id: string;
      requiredLevel: PermissionLevel;
    }> = [];

    resources.forEach((resource, index) => {
      const key = `${resource.type}:${resource.id}`;
      const cached = cachedValues[index];
      
      if (cached) {
        const parsed: PermissionCacheItem = JSON.parse(cached);
        results.set(key, {
          allowed: this.comparePermissionLevels(parsed.level, resource.requiredLevel) >= 0,
          level: parsed.level,
          inherited: false,
          source: 'cache',
        });
      } else {
        uncachedResources.push(resource);
      }
    });

    // 批量查询未缓存的权限
    if (uncachedResources.length > 0) {
      // 按资源类型分组
      const grouped = this.groupResourcesByType(uncachedResources);
      
      for (const [type, items] of Object.entries(grouped)) {
        const resourceIds = items.map(i => i.id);
        const permissions = await this.getBatchPermissions(
          tenantId,
          userId,
          type as ResourceType,
          resourceIds,
        );

        // 设置结果和缓存
        for (const item of items) {
          const key = `${type}:${item.id}`;
          const permission = permissions.get(item.id);
          
          if (permission) {
            results.set(key, permission);
            await this.setCachedPermission(
              userId,
              type as ResourceType,
              item.id,
              permission.level,
              {},
            );
          } else {
            results.set(key, {
              allowed: false,
              level: PermissionLevel.NONE,
              inherited: false,
            });
          }
        }
      }
    }

    return results;
  }

  /**
   * 获取用户对资源的所有权限
   */
  async getUserPermissions(
    tenantId: string,
    userId: string,
    resourceType: ResourceType,
    resourceId: string,
  ): Promise<Array<{ level: PermissionLevel; inherited: boolean; source: string }>> {
    const permissions: Array<{ level: PermissionLevel; inherited: boolean; source: string }> = [];

    // 1. 直接权限
    const directPermission = await this.permissionRepository.findOne({
      where: {
        tenantId,
        subjectType: 'user',
        subjectId: userId,
        resourceType,
        resourceId,
      },
    });
    if (directPermission) {
      permissions.push({
        level: directPermission.level,
        inherited: directPermission.inherited,
        source: 'direct',
      });
    }

    // 2. 角色权限
    const userRoles = await this.userRoleRepository
      .createQueryBuilder('ur')
      .innerJoin('ur.role', 'r')
      .where('ur.userId = :userId', { userId })
      .andWhere('r.tenantId = :tenantId', { tenantId })
      .andWhere('(ur.expiresAt IS NULL OR ur.expiresAt > :now)', { now: new Date() })
      .getMany();

    for (const userRole of userRoles) {
      const rolePermissions = await this.getRolePermissions(userRole.roleId);
      const permission = rolePermissions.find(
        p => p.resourceType === resourceType && p.resourceId === resourceId,
      );
      if (permission) {
        permissions.push({
          level: permission.level,
          inherited: true,
          source: `role:${userRole.roleId}`,
        });
      }
    }

    // 3. 组织权限
    const orgMembers = await this.organizationMemberRepository
      .createQueryBuilder('om')
      .where('om.userId = :userId', { userId })
      .andWhere('om.tenantId = :tenantId', { tenantId })
      .andWhere('om.isActive = true')
      .getMany();

    for (const orgMember of orgMembers) {
      const orgPermissions = await this.getOrganizationPermissions(orgMember.organizationId);
      const permission = orgPermissions.find(
        p => p.resourceType === resourceType && p.resourceId === resourceId,
      );
      if (permission) {
        permissions.push({
          level: permission.level,
          inherited: true,
          source: `organization:${orgMember.organizationId}`,
        });
      }
    }

    // 4. 公共权限
    const publicPermission = await this.permissionRepository.findOne({
      where: {
        tenantId,
        subjectType: 'public',
        subjectId: 'public',
        resourceType,
        resourceId,
      },
    });
    if (publicPermission) {
      permissions.push({
        level: publicPermission.level,
        inherited: true,
        source: 'public',
      });
    }

    return permissions;
  }

  /**
   * 授予权限
   */
  async grantPermission(
    tenantId: string,
    subjectType: 'user' | 'role' | 'organization',
    subjectId: string,
    resourceType: ResourceType,
    resourceId: string,
    level: PermissionLevel,
    grantedBy: string,
    restrictions?: any,
  ): Promise<Permission> {
    const permission = this.permissionRepository.create({
      tenantId,
      subjectType,
      subjectId,
      resourceType,
      resourceId,
      level,
      restrictions,
      grantedBy,
    });

    const saved = await this.permissionRepository.save(permission);

    // 清除相关缓存
    await this.invalidatePermissionCache(subjectId, resourceType, resourceId);

    this.logger.log(
      `Permission granted: ${subjectType}:${subjectId} -> ${level} on ${resourceType}:${resourceId}`,
    );

    return saved;
  }

  /**
   * 撤销权限
   */
  async revokePermission(
    tenantId: string,
    subjectType: 'user' | 'role' | 'organization',
    subjectId: string,
    resourceType: ResourceType,
    resourceId: string,
  ): Promise<void> {
    await this.permissionRepository.delete({
      tenantId,
      subjectType,
      subjectId,
      resourceType,
      resourceId,
    });

    // 清除相关缓存
    await this.invalidatePermissionCache(subjectId, resourceType, resourceId);

    this.logger.log(
      `Permission revoked: ${subjectType}:${subjectId} on ${resourceType}:${resourceId}`,
    );
  }

  /**
   * 批量撤销权限
   */
  async revokePermissionsByResource(
    tenantId: string,
    resourceType: ResourceType,
    resourceId: string,
  ): Promise<void> {
    const permissions = await this.permissionRepository.find({
      where: { tenantId, resourceType, resourceId },
    });

    await this.permissionRepository.delete({
      tenantId,
      resourceType,
      resourceId,
    });

    // 清除所有相关缓存
    for (const permission of permissions) {
      await this.invalidatePermissionCache(
        permission.subjectId,
        resourceType,
        resourceId,
      );
    }

    this.logger.log(
      `All permissions revoked for ${resourceType}:${resourceId}`,
    );
  }

  /**
   * 获取用户可访问的资源列表（用于权限裁剪）
   */
  async getAccessibleResources(
    tenantId: string,
    userId: string,
    resourceType: ResourceType,
    requiredLevel: PermissionLevel,
    resourceIds?: string[],
  ): Promise<Set<string>> {
    const accessible = new Set<string>();

    // 1. 获取用户的所有角色
    const userRoles = await this.userRoleRepository
      .createQueryBuilder('ur')
      .select('ur.roleId', 'roleId')
      .where('ur.userId = :userId', { userId })
      .andWhere('(ur.expiresAt IS NULL OR ur.expiresAt > :now)', { now: new Date() })
      .getRawMany();

    const roleIds = userRoles.map(r => r.roleId);

    // 2. 获取用户所属组织
    const orgMembers = await this.organizationMemberRepository
      .createQueryBuilder('om')
      .select('om.organizationId', 'organizationId')
      .where('om.userId = :userId', { userId })
      .andWhere('om.isActive = true')
      .getRawMany();

    const organizationIds = orgMembers.map(o => o.organizationId);

    // 3. 查询所有相关权限
    const queryBuilder = this.permissionRepository
      .createQueryBuilder('p')
      .select('p.resourceId', 'resourceId')
      .addSelect('p.level', 'level')
      .where('p.tenantId = :tenantId', { tenantId })
      .andWhere('p.resourceType = :resourceType', { resourceType })
      .andWhere(
        'CASE ' +
          'WHEN p.subjectType = :userType THEN p.subjectId = :userId ' +
          'WHEN p.subjectType = :roleType THEN p.subjectId IN (:...roleIds) ' +
          'WHEN p.subjectType = :orgType THEN p.subjectId IN (:...organizationIds) ' +
          'WHEN p.subjectType = :publicType THEN true ' +
          'END',
        {
          userType: 'user',
          roleType: 'role',
          orgType: 'organization',
          publicType: 'public',
          userId,
          roleIds,
          organizationIds,
        },
      );

    if (resourceIds && resourceIds.length > 0) {
      queryBuilder.andWhere('p.resourceId IN (:...resourceIds)', { resourceIds });
    }

    const permissions = await queryBuilder.getRawMany();

    // 4. 过滤满足权限级别的资源
    for (const permission of permissions) {
      if (this.comparePermissionLevels(permission.level, requiredLevel) >= 0) {
        accessible.add(permission.resourceId);
      }
    }

    return accessible;
  }

  /**
   * 获取资源的所有权限
   */
  async getResourcePermissions(
    tenantId: string,
    resourceType: ResourceType,
    resourceId: string,
  ): Promise<Permission[]> {
    return this.permissionRepository.find({
      where: { tenantId, resourceType, resourceId },
      relations: [],
    });
  }

  /**
   * 复制权限（用于复制资源时）
   */
  async copyPermissions(
    tenantId: string,
    sourceResource: { type: ResourceType; id: string },
    targetResource: { type: ResourceType; id: string },
  ): Promise<void> {
    const permissions = await this.permissionRepository.find({
      where: {
        tenantId,
        resourceType: sourceResource.type,
        resourceId: sourceResource.id,
      },
    });

    for (const permission of permissions) {
      await this.permissionRepository.save({
        ...permission,
        id: undefined,
        resourceType: targetResource.type,
        resourceId: targetResource.id,
      });
    }

    this.logger.log(
      `Permissions copied from ${sourceResource.type}:${sourceResource.id} to ${targetResource.type}:${targetResource.id}`,
    );
  }

  /**
   * 比较权限级别
   */
  private comparePermissionLevels(level1: PermissionLevel, level2: PermissionLevel): number {
    const levels = {
      [PermissionLevel.NONE]: 0,
      [PermissionLevel.READ]: 1,
      [PermissionLevel.COMMENT]: 2,
      [PermissionLevel.EDIT]: 3,
      [PermissionLevel.ADMIN]: 4,
      [PermissionLevel.OWNER]: 5,
    };
    return levels[level1] - levels[level2];
  }

  /**
   * 合并权限（取最高级别）
   */
  private mergePermissions(
    permissions: Array<{ level: PermissionLevel }>,
  ): PermissionLevel {
    if (permissions.length === 0) {
      return PermissionLevel.NONE;
    }

    let max = PermissionLevel.NONE;
    for (const permission of permissions) {
      if (this.comparePermissionLevels(permission.level, max) > 0) {
        max = permission.level;
      }
    }

    return max;
  }

  /**
   * 检查限制条件
   */
  private checkRestrictions(
    level: PermissionLevel,
    requiredLevel: PermissionLevel,
    restrictions: any,
  ): boolean {
    // 基本权限级别检查
    if (this.comparePermissionLevels(level, requiredLevel) < 0) {
      return false;
    }

    // 检查其他限制（如时间、IP等）
    if (restrictions?.expiresAt && new Date() > new Date(restrictions.expiresAt)) {
      return false;
    }

    return true;
  }

  /**
   * 获取权限限制
   */
  private async getPermissionRestrictions(
    userId: string,
    resourceType: ResourceType,
    resourceId: string,
  ): Promise<any> {
    const key = this.getPermissionCacheKey(userId, resourceType, resourceId);
    const cached = await this.redis.get(key);
    if (cached) {
      const parsed: PermissionCacheItem = JSON.parse(cached);
      return parsed.restrictions;
    }
    return {};
  }

  /**
   * 获取缓存的权限
   */
  private async getCachedPermission(
    userId: string,
    resourceType: ResourceType,
    resourceId: string,
  ): Promise<PermissionCacheItem | null> {
    const key = this.getPermissionCacheKey(userId, resourceType, resourceId);
    const cached = await this.redis.get(key);
    if (cached) {
      const parsed: PermissionCacheItem = JSON.parse(cached);
      if (parsed.expiresAt > Date.now()) {
        return parsed;
      }
    }
    return null;
  }

  /**
   * 设置缓存的权限
   */
  private async setCachedPermission(
    userId: string,
    resourceType: ResourceType,
    resourceId: string,
    level: PermissionLevel,
    restrictions: any,
  ): Promise<void> {
    const key = this.getPermissionCacheKey(userId, resourceType, resourceId);
    const value: PermissionCacheItem = {
      level,
      restrictions,
      expiresAt: Date.now() + this.CACHE_TTL * 1000,
    };
    await this.redis.setex(key, this.CACHE_TTL, JSON.stringify(value));
  }

  /**
   * 清除权限缓存
   */
  private async invalidatePermissionCache(
    subjectId: string,
    resourceType: ResourceType,
    resourceId: string,
  ): Promise<void> {
    const pattern = `permission:${subjectId}:${resourceType}:${resourceId}`;
    const keys = await this.redis.keys(pattern);
    if (keys.length > 0) {
      await this.redis.del(...keys);
    }
  }

  /**
   * 获取权限缓存键
   */
  private getPermissionCacheKey(
    userId: string,
    resourceType: ResourceType,
    resourceId: string,
  ): string {
    return `${this.PERMISSION_PREFIX}${userId}:${resourceType}:${resourceId}`;
  }

  /**
   * 获取角色权限
   */
  private async getRolePermissions(roleId: string): Promise<
    Array<{ resourceType: ResourceType; resourceId: string; level: PermissionLevel }>
  > {
    const key = `${this.ROLE_PERMISSIONS_PREFIX}${roleId}`;
    const cached = await this.redis.get(key);
    if (cached) {
      return JSON.parse(cached);
    }

    const role = await this.roleRepository.findOne({ where: { id: roleId } });
    const permissions = role?.permissions || [];

    await this.redis.setex(key, this.CACHE_TTL, JSON.stringify(permissions));
    return permissions;
  }

  /**
   * 获取组织权限
   */
  private async getOrganizationPermissions(
    organizationId: string,
  ): Promise<Array<{ resourceType: ResourceType; resourceId: string; level: PermissionLevel }>> {
    // 从缓存或数据库获取组织权限
    const key = `org_permissions:${organizationId}`;
    const cached = await this.redis.get(key);
    if (cached) {
      return JSON.parse(cached);
    }

    // 查询组织权限（简化实现）
    const permissions = await this.permissionRepository.find({
      where: { subjectType: 'organization', subjectId: organizationId },
    });

    const result = permissions.map(p => ({
      resourceType: p.resourceType,
      resourceId: p.resourceId,
      level: p.level,
    }));

    await this.redis.setex(key, this.CACHE_TTL, JSON.stringify(result));
    return result;
  }

  /**
   * 批量获取权限
   */
  private async getBatchPermissions(
    tenantId: string,
    userId: string,
    resourceType: ResourceType,
    resourceIds: string[],
  ): Promise<Map<string, PermissionCheckResult>> {
    const results = new Map<string, PermissionCheckResult>();

    // 查询批量权限
    const permissions = await this.permissionRepository
      .createQueryBuilder('p')
      .where('p.tenantId = :tenantId', { tenantId })
      .andWhere('p.resourceType = :resourceType', { resourceType })
      .andWhere('p.resourceId IN (:...resourceIds)', { resourceIds })
      .andWhere(
        '(p.subjectType = :userType AND p.subjectId = :userId) OR ' +
        '(p.subjectType = :publicType)',
        { userType: 'user', userId, publicType: 'public' }
      )
      .getMany();

    // 按资源 ID 分组并取最高权限
    const grouped = new Map<string, Permission[]>();
    for (const permission of permissions) {
      if (!grouped.has(permission.resourceId)) {
        grouped.set(permission.resourceId, []);
      }
      grouped.get(permission.resourceId)!.push(permission);
    }

    for (const resourceId of resourceIds) {
      const resourcePermissions = grouped.get(resourceId) || [];
      const maxLevel = this.mergePermissions(
        resourcePermissions.map(p => ({ level: p.level })),
      );

      results.set(resourceId, {
        allowed: maxLevel !== PermissionLevel.NONE,
        level: maxLevel,
        inherited: resourcePermissions.some(p => p.inherited),
      });
    }

    return results;
  }

  /**
   * 按资源类型分组
   */
  private groupResourcesByType(
    resources: Array<{ type: ResourceType; id: string; requiredLevel: PermissionLevel }>,
  ): Record<string, Array<{ type: ResourceType; id: string; requiredLevel: PermissionLevel }>> {
    const grouped: Record<string, any> = {};
    for (const resource of resources) {
      if (!grouped[resource.type]) {
        grouped[resource.type] = [];
      }
      grouped[resource.type].push(resource);
    }
    return grouped;
  }
}