import { Injectable, Logger, ConflictException, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository, DataSource } from 'typeorm';
import { Tenant } from '../../libs/common/src/entities/tenant.entity';
import { Organization } from '../../libs/common/src/entities/organization.entity';

/**
 * 租户配额信息
 */
export interface TenantQuota {
  maxUsers: number;
  maxStorage: number;
  maxDocuments: number;
  maxWorkflows: number;
  maxApiCallsPerMonth: number;
  currentUsage: {
    users: number;
    storage: number;
    documents: number;
    workflows: number;
    apiCalls: number;
  };
}

/**
 * 租户统计信息
 */
export interface TenantStats {
  totalUsers: number;
  totalDocuments: number;
  totalWorkflows: number;
  storageUsed: number;
  apiCallsThisMonth: number;
  activeUsers: number;
}

/**
 * 租户服务
 * 管理多租户的核心逻辑
 */
@Injectable()
export class TenantService {
  private readonly logger = new Logger(TenantService.name);

  constructor(
    @InjectRepository(Tenant)
    private tenantRepository: Repository<Tenant>,
    @InjectRepository(Organization)
    private organizationRepository: Repository<Organization>,
    private dataSource: DataSource,
  ) {}

  /**
   * 创建租户
   */
  async createTenant(data: {
    name: string;
    slug: string;
    plan: 'free' | 'pro' | 'enterprise';
    adminEmail: string;
    adminName: string;
  }): Promise<Tenant> {
    // 检查slug是否已存在
    const existing = await this.tenantRepository.findOne({
      where: { slug: data.slug },
    });

    if (existing) {
      throw new ConflictException('Tenant slug already exists');
    }

    // 使用事务创建租户和初始组织
    const queryRunner = this.dataSource.createQueryRunner();
    await queryRunner.connect();
    await queryRunner.startTransaction();

    try {
      // 创建租户
      const tenant = queryRunner.manager.create(Tenant, {
        name: data.name,
        slug: data.slug,
        plan: data.plan,
        status: 'active',
        settings: this.getDefaultSettings(data.plan),
        quota: this.getDefaultQuota(data.plan),
        metadata: {},
      });

      const savedTenant = await queryRunner.manager.save(tenant);

      // 创建根组织
      const rootOrganization = queryRunner.manager.create(Organization, {
        tenantId: savedTenant.id,
        name: `${data.name} - Root`,
        type: 'company',
        parentId: null,
        path: `/`,
        owner: data.adminEmail, // 临时使用email，稍后更新为userId
        members: [],
        settings: {
          defaultPermissions: [],
          inheritPermissions: true,
          memberVisibility: 'all',
        },
        permissions: [],
      });

      await queryRunner.manager.save(rootOrganization);

      // 创建默认数据库Schema（使用租户隔离）
      await this.createTenantSchema(savedTenant.id, queryRunner);

      await queryRunner.commitTransaction();
      
      this.logger.log(`Tenant created: ${savedTenant.id} (${savedTenant.slug})`);
      
      return savedTenant;
    } catch (error) {
      await queryRunner.rollbackTransaction();
      this.logger.error('Failed to create tenant', error);
      throw error;
    } finally {
      await queryRunner.release();
    }
  }

  /**
   * 获取租户信息
   */
  async getTenant(tenantId: string): Promise<Tenant> {
    const tenant = await this.tenantRepository.findOne({
      where: { id: tenantId },
    });

    if (!tenant) {
      throw new NotFoundException('Tenant not found');
    }

    return tenant;
  }

  /**
   * 通过slug获取租户
   */
  async getTenantBySlug(slug: string): Promise<Tenant> {
    const tenant = await this.tenantRepository.findOne({
      where: { slug },
    });

    if (!tenant) {
      throw new NotFoundException('Tenant not found');
    }

    return tenant;
  }

  /**
   * 更新租户信息
   */
  async updateTenant(
    tenantId: string,
    updates: Partial<Pick<Tenant, 'name' | 'settings' | 'status'>>,
  ): Promise<Tenant> {
    const tenant = await this.getTenant(tenantId);
    
    Object.assign(tenant, updates);
    
    return this.tenantRepository.save(tenant);
  }

  /**
   * 更新租户配额
   */
  async updateQuota(
    tenantId: string,
    quotaUpdates: Partial<TenantQuota>,
  ): Promise<Tenant> {
    const tenant = await this.getTenant(tenantId);
    
    if (quotaUpdates.maxUsers !== undefined) {
      tenant.quota.maxUsers = quotaUpdates.maxUsers;
    }
    if (quotaUpdates.maxStorage !== undefined) {
      tenant.quota.maxStorage = quotaUpdates.maxStorage;
    }
    if (quotaUpdates.maxDocuments !== undefined) {
      tenant.quota.maxDocuments = quotaUpdates.maxDocuments;
    }
    if (quotaUpdates.maxWorkflows !== undefined) {
      tenant.quota.maxWorkflows = quotaUpdates.maxWorkflows;
    }
    if (quotaUpdates.maxApiCallsPerMonth !== undefined) {
      tenant.quota.maxApiCallsPerMonth = quotaUpdates.maxApiCallsPerMonth;
    }
    
    return this.tenantRepository.save(tenant);
  }

  /**
   * 检查配额
   */
  async checkQuota(
    tenantId: string,
    quotaType: 'users' | 'storage' | 'documents' | 'workflows' | 'apiCalls',
    additionalAmount: number = 1,
  ): Promise<boolean> {
    const tenant = await this.getTenant(tenantId);
    const currentUsage = tenant.quota.currentUsage[quotaType];
    const maxQuota = tenant.quota[`max${quotaType.charAt(0).toUpperCase() + quotaType.slice(1)}` as keyof TenantQuota] as number;
    
    return currentUsage + additionalAmount <= maxQuota;
  }

  /**
   * 更新配额使用情况
   */
  async updateQuotaUsage(
    tenantId: string,
    quotaType: 'users' | 'storage' | 'documents' | 'workflows' | 'apiCalls',
    delta: number,
  ): Promise<void> {
    const tenant = await this.getTenant(tenantId);
    tenant.quota.currentUsage[quotaType] += delta;
    await this.tenantRepository.save(tenant);
  }

  /**
   * 获取租户统计信息
   */
  async getTenantStats(tenantId: string): Promise<TenantStats> {
    const tenant = await this.getTenant(tenantId);
    
    // 从各个服务聚合统计数据
    const stats: TenantStats = {
      totalUsers: tenant.quota.currentUsage.users,
      totalDocuments: tenant.quota.currentUsage.documents,
      totalWorkflows: tenant.quota.currentUsage.workflows,
      storageUsed: tenant.quota.currentUsage.storage,
      apiCallsThisMonth: tenant.quota.currentUsage.apiCalls,
      activeUsers: await this.getActiveUsersCount(tenantId),
    };
    
    return stats;
  }

  /**
   * 升级/降级租户计划
   */
  async changePlan(
    tenantId: string,
    newPlan: 'free' | 'pro' | 'enterprise',
  ): Promise<Tenant> {
    const tenant = await this.getTenant(tenantId);
    
    if (tenant.plan === newPlan) {
      return tenant;
    }
    
    const oldPlan = tenant.plan;
    tenant.plan = newPlan;
    tenant.quota = this.getDefaultQuota(newPlan);
    
    // 更新租户设置
    if (newPlan === 'enterprise') {
      tenant.settings.ssoEnabled = true;
      tenant.settings.twoFactorEnabled = true;
    }
    
    await this.tenantRepository.save(tenant);
    
    // 记录计划变更
    await this.recordPlanChange(tenantId, oldPlan, newPlan);
    
    this.logger.log(`Tenant ${tenantId} plan changed from ${oldPlan} to ${newPlan}`);
    
    return tenant;
  }

  /**
   * 暂停租户
   */
  async suspendTenant(tenantId: string, reason: string): Promise<Tenant> {
    const tenant = await this.getTenant(tenantId);
    
    tenant.status = 'suspended';
    tenant.metadata = {
      ...tenant.metadata,
      suspendedAt: new Date(),
      suspensionReason: reason,
    };
    
    await this.tenantRepository.save(tenant);
    
    // 通知所有服务租户已暂停
    await this.notifyTenantSuspension(tenantId, reason);
    
    this.logger.log(`Tenant ${tenantId} suspended: ${reason}`);
    
    return tenant;
  }

  /**
   * 恢复租户
   */
  async activateTenant(tenantId: string): Promise<Tenant> {
    const tenant = await this.getTenant(tenantId);
    
    tenant.status = 'active';
    delete tenant.metadata.suspendedAt;
    delete tenant.metadata.suspensionReason;
    
    await this.tenantRepository.save(tenant);
    
    // 通知所有服务租户已恢复
    await this.notifyTenantActivation(tenantId);
    
    this.logger.log(`Tenant ${tenantId} activated`);
    
    return tenant;
  }

  /**
   * 删除租户
   */
  async deleteTenant(tenantId: string): Promise<void> {
    // 使用事务删除租户及其所有数据
    const queryRunner = this.dataSource.createQueryRunner();
    await queryRunner.connect();
    await queryRunner.startTransaction();

    try {
      // 删除所有关联数据
      await this.deleteTenantData(tenantId, queryRunner);
      
      // 删除租户
      await queryRunner.manager.delete(Tenant, tenantId);
      
      // 删除数据库Schema
      await this.dropTenantSchema(tenantId, queryRunner);
      
      await queryRunner.commitTransaction();
      
      this.logger.log(`Tenant deleted: ${tenantId}`);
    } catch (error) {
      await queryRunner.rollbackTransaction();
      this.logger.error('Failed to delete tenant', error);
      throw error;
    } finally {
      await queryRunner.release();
    }
  }

  /**
   * 列出租户
   */
  async listTenants(filters: {
    status?: string;
    plan?: string;
    page?: number;
    limit?: number;
  }): Promise<{ items: Tenant[]; total: number }> {
    const { status, plan, page = 1, limit = 50 } = filters;
    
    const queryBuilder = this.tenantRepository.createQueryBuilder('tenant');
    
    if (status) {
      queryBuilder.andWhere('tenant.status = :status', { status });
    }
    
    if (plan) {
      queryBuilder.andWhere('tenant.plan = :plan', { plan });
    }
    
    const [items, total] = await queryBuilder
      .skip((page - 1) * limit)
      .take(limit)
      .orderBy('tenant.createdAt', 'DESC')
      .getManyAndCount();
    
    return { items, total };
  }

  /**
   * 获取租户组织结构
   */
  async getTenantOrganizations(tenantId: string): Promise<Organization[]> {
    return this.organizationRepository.find({
      where: { tenantId },
      order: { type: 'ASC', name: 'ASC' },
    });
  }

  /**
   * 验证租户访问权限
   */
  async validateTenantAccess(tenantId: string, userId: string): Promise<boolean> {
    // 检查用户是否属于该租户
    // 这里简化处理，实际应该从UserService查询
    return true;
  }

  /**
   * 获取默认设置
   */
  private getDefaultSettings(plan: string): Tenant['settings'] {
    const baseSettings = {
      timezone: 'UTC',
      locale: 'en',
      allowedDomains: [],
      ssoEnabled: false,
      twoFactorEnabled: false,
      customBranding: {},
    };

    if (plan === 'enterprise') {
      return {
        ...baseSettings,
        ssoEnabled: true,
        twoFactorEnabled: true,
      };
    }

    return baseSettings;
  }

  /**
   * 获取默认配额
   */
  private getDefaultQuota(plan: string): TenantQuota {
    switch (plan) {
      case 'free':
        return {
          maxUsers: 5,
          maxStorage: 1024 * 1024 * 1024, // 1GB
          maxDocuments: 100,
          maxWorkflows: 5,
          maxApiCallsPerMonth: 1000,
          currentUsage: {
            users: 0,
            storage: 0,
            documents: 0,
            workflows: 0,
            apiCalls: 0,
          },
        };
      
      case 'pro':
        return {
          maxUsers: 50,
          maxStorage: 10 * 1024 * 1024 * 1024, // 10GB
          maxDocuments: 5000,
          maxWorkflows: 100,
          maxApiCallsPerMonth: 50000,
          currentUsage: {
            users: 0,
            storage: 0,
            documents: 0,
            workflows: 0,
            apiCalls: 0,
          },
        };
      
      case 'enterprise':
        return {
          maxUsers: -1, // 无限制
          maxStorage: -1,
          maxDocuments: -1,
          maxWorkflows: -1,
          maxApiCallsPerMonth: -1,
          currentUsage: {
            users: 0,
            storage: 0,
            documents: 0,
            workflows: 0,
            apiCalls: 0,
          },
        };
      
      default:
        return this.getDefaultQuota('free');
    }
  }

  /**
   * 创建租户Schema
   */
  private async createTenantSchema(tenantId: string, queryRunner: any): Promise<void> {
    // 在PostgreSQL中创建独立的schema
    const schemaName = `tenant_${tenantId.replace(/-/g, '_')}`;
    await queryRunner.query(`CREATE SCHEMA IF NOT EXISTS "${schemaName}"`);
    
    // 创建租户特定的表
    // 这里简化处理，实际应该迁移完整的表结构
  }

  /**
   * 删除租户Schema
   */
  private async dropTenantSchema(tenantId: string, queryRunner: any): Promise<void> {
    const schemaName = `tenant_${tenantId.replace(/-/g, '_')}`;
    await queryRunner.query(`DROP SCHEMA IF EXISTS "${schemaName}" CASCADE`);
  }

  /**
   * 删除租户数据
   */
  private async deleteTenantData(tenantId: string, queryRunner: any): Promise<void> {
    // 删除组织结构
    await queryRunner.manager.delete(Organization, { tenantId });
    
    // 删除其他关联数据
    // 文档、用户、工作流等
  }

  /**
   * 获取活跃用户数
   */
  private async getActiveUsersCount(tenantId: string): Promise<number> {
    // 从UserService获取活跃用户统计
    return 0;
  }

  /**
   * 记录计划变更
   */
  private async recordPlanChange(
    tenantId: string,
    oldPlan: string,
    newPlan: string
  ): Promise<void> {
    // 记录到审计日志
    this.logger.log(`Tenant ${tenantId} plan changed: ${oldPlan} -> ${newPlan}`);
  }

  /**
   * 通知租户暂停
   */
  private async notifyTenantSuspension(tenantId: string, reason: string): Promise<void> {
    // 通过消息总线通知所有服务
    this.logger.log(`Notifying services of tenant suspension: ${tenantId}`);
  }

  /**
   * 通知租户激活
   */
  private async notifyTenantActivation(tenantId: string): Promise<void> {
    // 通过消息总线通知所有服务
    this.logger.log(`Notifying services of tenant activation: ${tenantId}`);
  }
}