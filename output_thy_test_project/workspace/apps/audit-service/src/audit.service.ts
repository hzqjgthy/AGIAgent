import { Injectable, Logger } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository, DataSource } from 'typeorm';
import { Redis } from 'ioredis';
import { AuditLog } from '../../libs/common/src/entities/audit-log.entity';

/**
 * 审计事件类型
 */
export enum AuditEventType {
  // 认证事件
  USER_LOGIN = 'user.login',
  USER_LOGOUT = 'user.logout',
  USER_REGISTER = 'user.register',
  PASSWORD_CHANGED = 'user.password_changed',
  TWO_FACTOR_ENABLED = 'user.2fa_enabled',
  TWO_FACTOR_DISABLED = 'user.2fa_disabled',
  
  // 授权事件
  PERMISSION_GRANTED = 'permission.granted',
  PERMISSION_REVOKED = 'permission.revoked',
  ROLE_ASSIGNED = 'role.assigned',
  ROLE_REMOVED = 'role.removed',
  
  // 文档事件
  DOCUMENT_CREATED = 'document.created',
  DOCUMENT_UPDATED = 'document.updated',
  DOCUMENT_DELETED = 'document.deleted',
  DOCUMENT_VIEWED = 'document.viewed',
  DOCUMENT_SHARED = 'document.shared',
  
  // 块事件
  BLOCK_CREATED = 'block.created',
  BLOCK_UPDATED = 'block.updated',
  BLOCK_DELETED = 'block.deleted',
  
  // 协作事件
  COLLABORATION_STARTED = 'collaboration.started',
  COLLABORATION_ENDED = 'collaboration.ended',
  COMMENT_ADDED = 'comment.added',
  COMMENT_DELETED = 'comment.deleted',
  
  // 数据库事件
  DATABASE_CREATED = 'database.created',
  DATABASE_UPDATED = 'database.updated',
  DATABASE_DELETED = 'database.deleted',
  DATABASE_ROW_CREATED = 'database.row_created',
  DATABASE_ROW_UPDATED = 'database.row_updated',
  DATABASE_ROW_DELETED = 'database.row_deleted',
  
  // 工作流事件
  WORKFLOW_CREATED = 'workflow.created',
  WORKFLOW_UPDATED = 'workflow.updated',
  WORKFLOW_DELETED = 'workflow.deleted',
  WORKFLOW_EXECUTED = 'workflow.executed',
  WORKFLOW_APPROVED = 'workflow.approved',
  WORKFLOW_REJECTED = 'workflow.rejected',
  
  // 搜索事件
  SEARCH_PERFORMED = 'search.performed',
  
  // 系统事件
  SYSTEM_ERROR = 'system.error',
  SYSTEM_WARNING = 'system.warning',
  API_CALLED = 'api.called',
  
  // 租户事件
  TENANT_CREATED = 'tenant.created',
  TENANT_UPDATED = 'tenant.updated',
  TENANT_SUSPENDED = 'tenant.suspended',
  TENANT_DELETED = 'tenant.deleted',
}

/**
 * 审计日志查询
 */
export interface AuditLogQuery {
  tenantId?: string;
  userId?: string;
  eventType?: AuditEventType;
  resourceType?: string;
  resourceId?: string;
  startDate?: Date;
  endDate?: Date;
  page?: number;
  limit?: number;
  includeDetails?: boolean;
}

/**
 * 审计统计
 */
export interface AuditStatistics {
  totalEvents: number;
  eventsByType: Record<string, number>;
  eventsByUser: Record<string, number>;
  eventsByResource: Record<string, number>;
  topUsers: Array<{ userId: string; count: number }>;
  topResources: Array<{ resourceType: string; resourceId: string; count: number }>;
  errorCount: number;
  warningCount: number;
}

/**
 * 合规报告
 */
export interface ComplianceReport {
  period: {
    start: Date;
    end: Date;
  };
  tenantId: string;
  summary: {
    totalUsers: number;
    activeUsers: number;
    totalEvents: number;
    sensitiveEvents: number;
    complianceViolations: number;
  };
  accessLogs: Array<{
    userId: string;
    action: string;
    resource: string;
    timestamp: Date;
  }>;
  dataAccess: {
    documentsAccessed: number;
    databasesAccessed: number;
    searchesPerformed: number;
  };
  securityEvents: Array<{
    type: string;
    severity: 'low' | 'medium' | 'high' | 'critical';
    description: string;
    timestamp: Date;
  }>;
}

/**
 * 审计服务
 * 提供完整的审计日志和合规报告功能
 */
@Injectable()
export class AuditService {
  private readonly logger = new Logger(AuditService.name);
  private redis: Redis;
  
  // 批量写入缓冲区
  private logBuffer: AuditLog[] = [];
  private readonly BUFFER_SIZE = 100;
  private readonly BUFFER_FLUSH_INTERVAL = 5000; // 5秒

  constructor(
    @InjectRepository(AuditLog)
    private auditLogRepository: Repository<AuditLog>,
    private dataSource: DataSource,
  ) {
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
    
    // 启动定期刷新
    this.startBufferFlush();
  }

  /**
   * 记录审计事件
   * 这是主要的审计日志入口
   */
  async logEvent(data: {
    tenantId: string;
    eventType: AuditEventType;
    userId: string;
    resourceType?: string;
    resourceId?: string;
    action: string;
    details?: any;
    metadata?: {
      ipAddress?: string;
      userAgent?: string;
      requestId?: string;
      sessionId?: string;
    };
    severity?: 'info' | 'warning' | 'error' | 'critical';
  }): Promise<void> {
    // 1. 创建审计日志条目
    const auditLog: AuditLog = {
      id: this.generateLogId(),
      tenantId: data.tenantId,
      eventType: data.eventType,
      userId: data.userId,
      resourceType: data.resourceType,
      resourceId: data.resourceId,
      action: data.action,
      details: data.details || {},
      metadata: data.metadata || {},
      severity: data.severity || 'info',
      timestamp: new Date(),
      digitalSignature: '', // 稍后添加
    };

    // 2. 添加数字签名（防篡改）
    auditLog.digitalSignature = await this.signAuditLog(auditLog);

    // 3. 添加到缓冲区
    this.logBuffer.push(auditLog);

    // 4. 如果缓冲区满了，立即刷新
    if (this.logBuffer.length >= this.BUFFER_SIZE) {
      await this.flushBuffer();
    }

    // 5. 同时发送到实时监控系统
    await this.sendToMonitoring(auditLog);

    // 6. 敏感事件立即告警
    if (this.isSensitiveEvent(auditLog)) {
      await this.triggerAlert(auditLog);
    }

    this.logger.debug(`Audit event logged: ${auditLog.eventType}`);
  }

  /**
   * 查询审计日志
   */
  async queryLogs(query: AuditLogQuery): Promise<{
    items: AuditLog[];
    total: number;
    page: number;
    limit: number;
  }> {
    const queryBuilder = this.auditLogRepository.createQueryBuilder('log');

    // 租户过滤
    if (query.tenantId) {
      queryBuilder.andWhere('log.tenantId = :tenantId', { tenantId: query.tenantId });
    }

    // 用户过滤
    if (query.userId) {
      queryBuilder.andWhere('log.userId = :userId', { userId: query.userId });
    }

    // 事件类型过滤
    if (query.eventType) {
      queryBuilder.andWhere('log.eventType = :eventType', { eventType: query.eventType });
    }

    // 资源过滤
    if (query.resourceType) {
      queryBuilder.andWhere('log.resourceType = :resourceType', { resourceType: query.resourceType });
    }

    if (query.resourceId) {
      queryBuilder.andWhere('log.resourceId = :resourceId', { resourceId: query.resourceId });
    }

    // 时间范围过滤
    if (query.startDate) {
      queryBuilder.andWhere('log.timestamp >= :startDate', { startDate: query.startDate });
    }

    if (query.endDate) {
      queryBuilder.andWhere('log.timestamp <= :endDate', { endDate: query.endDate });
    }

    // 分页
    const page = query.page || 1;
    const limit = query.limit || 50;

    const [items, total] = await queryBuilder
      .orderBy('log.timestamp', 'DESC')
      .skip((page - 1) * limit)
      .take(limit)
      .getManyAndCount();

    // 如果不包含详细信息，清空details字段
    if (!query.includeDetails) {
      items.forEach(item => {
        item.details = {};
      });
    }

    return {
      items,
      total,
      page,
      limit,
    };
  }

  /**
   * 获取审计统计
   */
  async getStatistics(query: {
    tenantId: string;
    startDate?: Date;
    endDate?: Date;
  }): Promise<AuditStatistics> {
    const queryBuilder = this.auditLogRepository.createQueryBuilder('log')
      .where('log.tenantId = :tenantId', { tenantId: query.tenantId });

    if (query.startDate) {
      queryBuilder.andWhere('log.timestamp >= :startDate', { startDate: query.startDate });
    }

    if (query.endDate) {
      queryBuilder.andWhere('log.timestamp <= :endDate', { endDate: query.endDate });
    }

    const logs = await queryBuilder.getMany();

    const stats: AuditStatistics = {
      totalEvents: logs.length,
      eventsByType: {},
      eventsByUser: {},
      eventsByResource: {},
      topUsers: [],
      topResources: [],
      errorCount: 0,
      warningCount: 0,
    };

    // 统计事件类型
    for (const log of logs) {
      stats.eventsByType[log.eventType] = (stats.eventsByType[log.eventType] || 0) + 1;
      stats.eventsByUser[log.userId] = (stats.eventsByUser[log.userId] || 0) + 1;

      if (log.severity === 'error') {
        stats.errorCount++;
      } else if (log.severity === 'warning') {
        stats.warningCount++;
      }

      const resourceKey = `${log.resourceType}:${log.resourceId}`;
      stats.eventsByResource[resourceKey] = (stats.eventsByResource[resourceKey] || 0) + 1;
    }

    // 获取top用户
    const userEntries = Object.entries(stats.eventsByUser)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10);
    stats.topUsers = userEntries.map(([userId, count]) => ({ userId, count }));

    // 获取top资源
    const resourceEntries = Object.entries(stats.eventsByResource)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10);
    stats.topResources = resourceEntries.map(([key, count]) => {
      const [resourceType, resourceId] = key.split(':');
      return { resourceType, resourceId, count };
    });

    return stats;
  }

  /**
   * 生成合规报告
   */
  async generateComplianceReport(params: {
    tenantId: string;
    startDate: Date;
    endDate: Date;
  }): Promise<ComplianceReport> {
    // 1. 查询时间段内所有事件
    const logs = await this.queryLogs({
      tenantId: params.tenantId,
      startDate: params.startDate,
      endDate: params.endDate,
      includeDetails: true,
    });

    // 2. 分析访问日志
    const accessLogs = logs.items
      .filter(log => 
        log.eventType.startsWith('document.') ||
        log.eventType.startsWith('database.') ||
        log.eventType.startsWith('workflow.')
      )
      .map(log => ({
        userId: log.userId,
        action: log.action,
        resource: `${log.resourceType}:${log.resourceId}`,
        timestamp: log.timestamp,
      }));

    // 3. 统计数据访问
    const dataAccess = {
      documentsAccessed: logs.items.filter(l => l.resourceType === 'document').length,
      databasesAccessed: logs.items.filter(l => l.resourceType === 'database').length,
      searchesPerformed: logs.items.filter(l => l.eventType === AuditEventType.SEARCH_PERFORMED).length,
    };

    // 4. 识别安全事件
    const securityEvents = logs.items
      .filter(log => 
        log.severity === 'error' || 
        log.severity === 'critical' ||
        this.isSensitiveEvent(log)
      )
      .map(log => ({
        type: log.eventType,
        severity: log.severity === 'critical' ? 'critical' : 
                 log.severity === 'error' ? 'high' : 'medium' as any,
        description: log.action,
        timestamp: log.timestamp,
      }));

    // 5. 统计活跃用户
    const activeUsers = new Set(logs.items.map(l => l.userId)).size;

    // 6. 统计敏感事件
    const sensitiveEvents = logs.items.filter(l => this.isSensitiveEvent(l)).length;

    // 7. 检测合规违规
    const complianceViolations = await this.detectComplianceViolations(logs.items);

    const report: ComplianceReport = {
      period: {
        start: params.startDate,
        end: params.endDate,
      },
      tenantId: params.tenantId,
      summary: {
        totalUsers: activeUsers,
        activeUsers,
        totalEvents: logs.total,
        sensitiveEvents,
        complianceViolations: complianceViolations.length,
      },
      accessLogs: accessLogs.slice(0, 1000), // 限制数量
      dataAccess,
      securityEvents,
    };

    // 8. 保存报告
    await this.saveComplianceReport(report);

    return report;
  }

  /**
   * 导出审计日志
   */
  async exportLogs(query: AuditLogQuery, format: 'json' | 'csv' | 'excel'): Promise<Buffer> {
    const { items } = await this.queryLogs({
      ...query,
      limit: 10000, // 导出限制
    });

    switch (format) {
      case 'json':
        return Buffer.from(JSON.stringify(items, null, 2), 'utf-8');
      
      case 'csv':
        return this.exportToCSV(items);
      
      case 'excel':
        return this.exportToExcel(items);
      
      default:
        throw new Error(`Unsupported export format: ${format}`);
    }
  }

  /**
   * 验证审计日志完整性
   */
  async verifyLogIntegrity(logId: string): Promise<boolean> {
    const log = await this.auditLogRepository.findOne({ where: { id: logId } });
    if (!log) {
      return false;
    }

    // 重新生成签名并比对
    const expectedSignature = await this.signAuditLog(log);
    return log.digitalSignature === expectedSignature;
  }

  /**
   * 刷新缓冲区
   */
  private async flushBuffer(): Promise<void> {
    if (this.logBuffer.length === 0) {
      return;
    }

    const logsToFlush = [...this.logBuffer];
    this.logBuffer = [];

    try {
      // 批量插入数据库
      await this.auditLogRepository
        .createQueryBuilder()
        .insert()
        .into(AuditLog)
        .values(logsToFlush)
        .execute();

      this.logger.debug(`Flushed ${logsToFlush.length} audit logs to database`);
    } catch (error) {
      this.logger.error('Failed to flush audit logs', error);
      
      // 失败时放回缓冲区
      this.logBuffer.unshift(...logsToFlush);
    }
  }

  /**
   * 启动定期刷新
   */
  private startBufferFlush(): void {
    setInterval(() => {
      this.flushBuffer();
    }, this.BUFFER_FLUSH_INTERVAL);
  }

  /**
   * 签名审计日志
   */
  private async signAuditLog(log: AuditLog): Promise<string> {
    const crypto = require('crypto');
    
    // 创建待签名内容
    const content = `${log.id}|${log.tenantId}|${log.eventType}|${log.userId}|${log.timestamp.getTime()}|${JSON.stringify(log.details)}`;
    
    // 使用HMAC签名
    const secret = process.env.AUDIT_SIGNATURE_SECRET || 'default-secret';
    const signature = crypto
      .createHmac('sha256', secret)
      .update(content)
      .digest('hex');
    
    return signature;
  }

  /**
   * 判断是否为敏感事件
   */
  private isSensitiveEvent(log: AuditLog): boolean {
    const sensitiveTypes = [
      AuditEventType.PERMISSION_GRANTED,
      AuditEventType.PERMISSION_REVOKED,
      AuditEventType.DOCUMENT_DELETED,
      AuditEventType.DATABASE_DELETED,
      AuditEventType.WORKFLOW_DELETED,
      AuditEventType.TENANT_SUSPENDED,
      AuditEventType.TENANT_DELETED,
      AuditEventType.PASSWORD_CHANGED,
      AuditEventType.SYSTEM_ERROR,
    ];

    return sensitiveTypes.includes(log.eventType as AuditEventType) || 
           log.severity === 'critical';
  }

  /**
   * 触发告警
   */
  private async triggerAlert(log: AuditLog): Promise<void> {
    const alert = {
      type: 'audit.alert',
      severity: log.severity,
      eventType: log.eventType,
      tenantId: log.tenantId,
      userId: log.userId,
      message: `Sensitive event detected: ${log.action}`,
      timestamp: new Date(),
    };

    // 发送到告警系统
    await this.redis.publish('alerts:audit', JSON.stringify(alert));
    
    this.logger.warn(`Audit alert triggered: ${log.eventType}`);
  }

  /**
   * 发送到监控系统
   */
  private async sendToMonitoring(log: AuditLog): Promise<void> {
    const metric = {
      name: 'audit.event',
      type: 'counter',
      tags: {
        tenantId: log.tenantId,
        eventType: log.eventType,
        resourceType: log.resourceType || 'none',
        severity: log.severity,
      },
      value: 1,
    };

    // 发送到指标收集系统
    await this.redis.publish('metrics:audit', JSON.stringify(metric));
  }

  /**
   * 导出为CSV
   */
  private exportToCSV(logs: AuditLog[]): Buffer {
    const headers = ['ID', 'Timestamp', 'Tenant', 'Event Type', 'User', 'Resource', 'Action', 'Severity'];
    const rows = logs.map(log => [
      log.id,
      log.timestamp.toISOString(),
      log.tenantId,
      log.eventType,
      log.userId,
      `${log.resourceType}:${log.resourceId}`,
      log.action,
      log.severity,
    ]);

    const csvContent = [
      headers.join(','),
      ...rows.map(row => row.map(cell => `"${cell}"`).join(',')),
    ].join('\n');

    return Buffer.from(csvContent, 'utf-8');
  }

  /**
   * 导出为Excel
   */
  private exportToExcel(logs: AuditLog[]): Buffer {
    // 这里简化处理，实际应该使用exceljs库
    return this.exportToCSV(logs);
  }

  /**
   * 保存合规报告
   */
  private async saveComplianceReport(report: ComplianceReport): Promise<void> {
    const key = `compliance:report:${report.tenantId}:${Date.now()}`;
    await this.redis.setex(key, 2592000, JSON.stringify(report)); // 30天
  }

  /**
   * 检测合规违规
   */
  private async detectComplianceViolations(logs: AuditLog[]): Promise<Array<{
    type: string;
    description: string;
    severity: string;
  }>> {
    const violations = [];

    // 检测异常访问模式
    const userAccessCount = new Map<string, number>();
    for (const log of logs) {
      const key = `${log.userId}:${log.resourceType}`;
      userAccessCount.set(key, (userAccessCount.get(key) || 0) + 1);
      
      // 如果单个用户在短时间内访问同一资源类型超过100次
      if (userAccessCount.get(key) > 100) {
        violations.push({
          type: 'excessive_access',
          description: `User ${log.userId} accessed ${log.resourceType} ${userAccessCount.get(key)} times`,
          severity: 'medium',
        });
      }
    }

    // 检测权限提升
    const permissionEvents = logs.filter(l => 
      l.eventType === AuditEventType.PERMISSION_GRANTED ||
      l.eventType === AuditEventType.ROLE_ASSIGNED
    );
    
    if (permissionEvents.length > 50) {
      violations.push({
        type: 'excessive_permission_changes',
        description: `Too many permission changes detected: ${permissionEvents.length}`,
        severity: 'high',
      });
    }

    return violations;
  }

  /**
   * 生成日志ID
   */
  private generateLogId(): string {
    return `audit_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 清理旧日志
   */
  @Interval(86400000) // 每天执行
  async cleanupOldLogs(): Promise<void> {
    const retentionDays = parseInt(process.env.AUDIT_LOG_RETENTION_DAYS || '90');
    const cutoffDate = new Date();
    cutoffDate.setDate(cutoffDate.getDate() - retentionDays);

    try {
      const result = await this.auditLogRepository
        .createQueryBuilder()
        .delete()
        .where('timestamp < :cutoffDate', { cutoffDate })
        .execute();

      this.logger.log(`Cleaned up ${result.affected} old audit logs`);
    } catch (error) {
      this.logger.error('Failed to cleanup old audit logs', error);
    }
  }
}