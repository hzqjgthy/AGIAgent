import { Injectable, Logger } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository, DataSource } from 'typeorm';
import { Redis } from 'ioredis';
import { 
  Database, 
  DatabaseRow, 
  DatabaseField, 
  DatabaseView,
  FieldTypes,
  ViewTypes 
} from '@collabflow/shared';
import { EventEmitter2 } from '@nestjs/event-emitter';

/**
 * 数据库操作类型
 */
export enum DatabaseOperationType {
  ROW_CREATE = 'row_create',
  ROW_UPDATE = 'row_update',
  ROW_DELETE = 'row_delete',
  FIELD_CREATE = 'field_create',
  FIELD_UPDATE = 'field_update',
  FIELD_DELETE = 'field_delete',
  VIEW_CREATE = 'view_create',
  VIEW_UPDATE = 'view_update',
  VIEW_DELETE = 'view_delete',
}

/**
 * 数据库变更事件
 */
export interface DatabaseChangeEvent {
  databaseId: string;
  operation: DatabaseOperationType;
  data: any;
  userId: string;
  timestamp: Date;
}

/**
 * 数据库查询参数
 */
export interface DatabaseQuery {
  databaseId: string;
  viewId?: string;
  filter?: {
    fieldId: string;
    operator: 'eq' | 'ne' | 'gt' | 'lt' | 'gte' | 'lte' | 'contains' | 'startsWith' | 'endsWith';
    value: any;
  }[];
  sort?: {
    fieldId: string;
    direction: 'asc' | 'desc';
  }[];
  pagination?: {
    page: number;
    limit: number;
  };
}

/**
 * 数据库查询结果
 */
export interface DatabaseQueryResult {
  rows: DatabaseRow[];
  total: number;
  fields: DatabaseField[];
  view?: DatabaseView;
}

/**
 * 数据库服务
 * 处理结构化数据库的核心逻辑
 */
@Injectable()
export class DatabaseService {
  private readonly logger = new Logger(DatabaseService.name);
  private redis: Redis;

  constructor(
    @InjectRepository(Database)
    private databaseRepository: Repository<Database>,
    @InjectRepository(DatabaseRow)
    private rowRepository: Repository<DatabaseRow>,
    @InjectRepository(DatabaseField)
    private fieldRepository: Repository<DatabaseField>,
    @InjectRepository(DatabaseView)
    private viewRepository: Repository<DatabaseView>,
    private dataSource: DataSource,
    private eventEmitter: EventEmitter2,
  ) {
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
  }

  /**
   * 创建数据库
   */
  async createDatabase(
    tenantId: string,
    data: {
      title: string;
      description?: string;
      icon?: string;
      fields?: Partial<DatabaseField>[];
      views?: Partial<DatabaseView>[];
      createdById: string;
      parentId?: string;
    }
  ): Promise<Database> {
    const queryRunner = this.dataSource.createQueryRunner();
    await queryRunner.connect();
    await queryRunner.startTransaction();

    try {
      // 创建数据库
      const database = queryRunner.manager.create(Database, {
        id: this.generateId(),
        tenantId,
        title: data.title,
        description: data.description,
        icon: data.icon,
        createdById: data.createdById,
        parentId: data.parentId,
        createdAt: new Date(),
        updatedAt: new Date(),
      });

      await queryRunner.manager.save(database);

      // 创建默认字段
      const defaultFields: DatabaseField[] = [
        {
          id: this.generateId(),
          databaseId: database.id,
          tenantId,
          name: 'Name',
          type: FieldTypes.TEXT,
          config: {},
          order: 0,
          createdAt: new Date(),
          updatedAt: new Date(),
        },
        {
          id: this.generateId(),
          databaseId: database.id,
          tenantId,
          name: 'Created at',
          type: FieldTypes.CREATED_TIME,
          config: {},
          order: 1,
          createdAt: new Date(),
          updatedAt: new Date(),
        },
        {
          id: this.generateId(),
          databaseId: database.id,
          tenantId,
          name: 'Created by',
          type: FieldTypes.CREATED_BY,
          config: {},
          order: 2,
          createdAt: new Date(),
          updatedAt: new Date(),
        },
      ];

      for (const field of defaultFields) {
        await queryRunner.manager.save(DatabaseField, field);
      }

      // 创建默认视图
      const defaultViews: DatabaseView[] = [
        {
          id: this.generateId(),
          databaseId: database.id,
          tenantId,
          name: 'Table',
          type: ViewTypes.TABLE,
          config: {},
          order: 0,
          createdAt: new Date(),
          updatedAt: new Date(),
        },
      ];

      for (const view of defaultViews) {
        await queryRunner.manager.save(DatabaseView, view);
      }

      await queryRunner.commitTransaction();

      this.logger.log(`Database created: ${database.id}`);

      // 清除缓存
      await this.clearDatabaseCache(database.id);

      return database;
    } catch (error) {
      await queryRunner.rollbackTransaction();
      this.logger.error('Failed to create database', error);
      throw error;
    } finally {
      await queryRunner.release();
    }
  }

  /**
   * 获取数据库
   */
  async getDatabase(databaseId: string): Promise<Database | null> {
    // 先检查缓存
    const cacheKey = `database:${databaseId}`;
    const cached = await this.redis.get(cacheKey);
    if (cached) {
      return JSON.parse(cached);
    }

    const database = await this.databaseRepository.findOne({
      where: { id: databaseId },
    });

    if (database) {
      await this.redis.setex(cacheKey, 300, JSON.stringify(database));
    }

    return database;
  }

  /**
   * 查询数据库数据
   */
  async queryDatabase(query: DatabaseQuery): Promise<DatabaseQueryResult> {
    const { databaseId, viewId, filter, sort, pagination } = query;

    // 获取数据库
    const database = await this.getDatabase(databaseId);
    if (!database) {
      throw new Error('Database not found');
    }

    // 获取视图
    let view: DatabaseView | undefined;
    if (viewId) {
      view = await this.viewRepository.findOne({
        where: { id: viewId },
      });
    }

    // 构建查询
    const queryBuilder = this.rowRepository
      .createQueryBuilder('row')
      .where('row.databaseId = :databaseId', { databaseId })
      .leftJoinAndSelect('row.cells', 'cell');

    // 应用过滤
    if (filter && filter.length > 0) {
      const conditions = filter.map(f => {
        switch (f.operator) {
          case 'eq':
            return `cell.fieldId = '${f.fieldId}' AND cell.value = :value_${f.fieldId}`;
          case 'ne':
            return `cell.fieldId = '${f.fieldId}' AND cell.value != :value_${f.fieldId}`;
          case 'contains':
            return `cell.fieldId = '${f.fieldId}' AND cell.value LIKE :value_${f.fieldId}`;
          default:
            return `cell.fieldId = '${f.fieldId}'`;
        }
      });

      queryBuilder.andWhere(`(${conditions.join(') OR (')})`);
    }

    // 应用排序
    if (sort && sort.length > 0) {
      const orderBy = sort.map(s => `cell.fieldId = '${s.fieldId}'`).join(', ');
      queryBuilder.orderBy(orderBy);
    }

    // 应用分页
    const page = pagination?.page || 1;
    const limit = pagination?.limit || 50;
    queryBuilder.skip((page - 1) * limit).take(limit);

    // 执行查询
    const [rows, total] = await queryBuilder.getManyAndCount();

    // 获取字段
    const fields = await this.fieldRepository.find({
      where: { databaseId },
      order: { order: 'ASC' },
    });

    return {
      rows,
      total,
      fields,
      view,
    };
  }

  /**
   * 创建行
   */
  async createRow(
    databaseId: string,
    data: {
      cells: Array<{
        fieldId: string;
        value: any;
      }>;
      createdById: string;
    }
  ): Promise<DatabaseRow> {
    const queryRunner = this.dataSource.createQueryRunner();
    await queryRunner.connect();
    await queryRunner.startTransaction();

    try {
      // 创建行
      const row = queryRunner.manager.create(DatabaseRow, {
        id: this.generateId(),
        databaseId,
        createdById: data.createdById,
        createdAt: new Date(),
        updatedAt: new Date(),
      });

      await queryRunner.manager.save(row);

      // 创建单元格
      for (const cellData of data.cells) {
        await queryRunner.manager.save('DatabaseCell', {
          id: this.generateId(),
          rowId: row.id,
          fieldId: cellData.fieldId,
          value: cellData.value,
          updatedAt: new Date(),
        });
      }

      await queryRunner.commitTransaction();

      // 清除缓存
      await this.clearDatabaseCache(databaseId);

      // 发送事件
      this.eventEmitter.emit('database.changed', {
        databaseId,
        operation: DatabaseOperationType.ROW_CREATE,
        data: { row },
        userId: data.createdById,
        timestamp: new Date(),
      } as DatabaseChangeEvent);

      return row;
    } catch (error) {
      await queryRunner.rollbackTransaction();
      this.logger.error('Failed to create row', error);
      throw error;
    } finally {
      await queryRunner.release();
    }
  }

  /**
   * 更新行
   */
  async updateRow(
    rowId: string,
    data: {
      cells: Array<{
        fieldId: string;
        value: any;
      }>;
      updatedById: string;
    }
  ): Promise<DatabaseRow> {
    const queryRunner = this.dataSource.createQueryRunner();
    await queryRunner.connect();
    await queryRunner.startTransaction();

    try {
      // 获取行
      const row = await queryRunner.manager.findOne(DatabaseRow, {
        where: { id: rowId },
      });

      if (!row) {
        throw new Error('Row not found');
      }

      // 更新单元格
      for (const cellData of data.cells) {
        // 查找现有单元格
        let cell = await queryRunner.manager.findOne('DatabaseCell', {
          where: {
            rowId,
            fieldId: cellData.fieldId,
          },
        });

        if (cell) {
          // 更新
          await queryRunner.manager.update('DatabaseCell', cell.id, {
            value: cellData.value,
            updatedAt: new Date(),
          });
        } else {
          // 创建
          await queryRunner.manager.save('DatabaseCell', {
            id: this.generateId(),
            rowId,
            fieldId: cellData.fieldId,
            value: cellData.value,
            updatedAt: new Date(),
          });
        }
      }

      // 更新行时间戳
      await queryRunner.manager.update(DatabaseRow, rowId, {
        updatedAt: new Date(),
      });

      await queryRunner.commitTransaction();

      // 清除缓存
      await this.clearDatabaseCache(row.databaseId);

      // 发送事件
      this.eventEmitter.emit('database.changed', {
        databaseId: row.databaseId,
        operation: DatabaseOperationType.ROW_UPDATE,
        data: { rowId, cells: data.cells },
        userId: data.updatedById,
        timestamp: new Date(),
      } as DatabaseChangeEvent);

      return row;
    } catch (error) {
      await queryRunner.rollbackTransaction();
      this.logger.error('Failed to update row', error);
      throw error;
    } finally {
      await queryRunner.release();
    }
  }

  /**
   * 删除行
   */
  async deleteRow(rowId: string, userId: string): Promise<void> {
    const queryRunner = this.dataSource.createQueryRunner();
    await queryRunner.connect();
    await queryRunner.startTransaction();

    try {
      // 获取行
      const row = await queryRunner.manager.findOne(DatabaseRow, {
        where: { id: rowId },
      });

      if (!row) {
        throw new Error('Row not found');
      }

      // 删除单元格
      await queryRunner.manager.delete('DatabaseCell', { rowId });

      // 删除行
      await queryRunner.manager.delete(DatabaseRow, rowId);

      await queryRunner.commitTransaction();

      // 清除缓存
      await this.clearDatabaseCache(row.databaseId);

      // 发送事件
      this.eventEmitter.emit('database.changed', {
        databaseId: row.databaseId,
        operation: DatabaseOperationType.ROW_DELETE,
        data: { rowId },
        userId,
        timestamp: new Date(),
      } as DatabaseChangeEvent);

      this.logger.log(`Row deleted: ${rowId}`);
    } catch (error) {
      await queryRunner.rollbackTransaction();
      this.logger.error('Failed to delete row', error);
      throw error;
    } finally {
      await queryRunner.release();
    }
  }

  /**
   * 创建字段
   */
  async createField(
    databaseId: string,
    data: {
      name: string;
      type: FieldTypes;
      config: any;
      order: number;
      createdById: string;
    }
  ): Promise<DatabaseField> {
    const field = this.fieldRepository.create({
      id: this.generateId(),
      databaseId,
      tenantId: data.createdById, // 临时使用
      name: data.name,
      type: data.type,
      config: data.config,
      order: data.order,
      createdAt: new Date(),
      updatedAt: new Date(),
    });

    await this.fieldRepository.save(field);

    // 清除缓存
    await this.clearDatabaseCache(databaseId);

    // 发送事件
    this.eventEmitter.emit('database.changed', {
      databaseId,
      operation: DatabaseOperationType.FIELD_CREATE,
      data: { field },
      userId: data.createdById,
      timestamp: new Date(),
    } as DatabaseChangeEvent);

    return field;
  }

  /**
   * 更新字段
   */
  async updateField(
    fieldId: string,
    data: Partial<DatabaseField>,
    userId: string
  ): Promise<DatabaseField> {
    const field = await this.fieldRepository.findOne({
      where: { id: fieldId },
    });

    if (!field) {
      throw new Error('Field not found');
    }

    Object.assign(field, data);
    field.updatedAt = new Date();

    await this.fieldRepository.save(field);

    // 清除缓存
    await this.clearDatabaseCache(field.databaseId);

    // 发送事件
    this.eventEmitter.emit('database.changed', {
      databaseId: field.databaseId,
      operation: DatabaseOperationType.FIELD_UPDATE,
      data: { fieldId, data },
      userId,
      timestamp: new Date(),
    } as DatabaseChangeEvent);

    return field;
  }

  /**
   * 删除字段
   */
  async deleteField(fieldId: string, userId: string): Promise<void> {
    const field = await this.fieldRepository.findOne({
      where: { id: fieldId },
    });

    if (!field) {
      throw new Error('Field not found');
    }

    await this.fieldRepository.delete(fieldId);

    // 清除缓存
    await this.clearDatabaseCache(field.databaseId);

    // 发送事件
    this.eventEmitter.emit('database.changed', {
      databaseId: field.databaseId,
      operation: DatabaseOperationType.FIELD_DELETE,
      data: { fieldId },
      userId,
      timestamp: new Date(),
    } as DatabaseChangeEvent);

    this.logger.log(`Field deleted: ${fieldId}`);
  }

  /**
   * 创建视图
   */
  async createView(
    databaseId: string,
    data: {
      name: string;
      type: ViewTypes;
      config: any;
      order: number;
      createdById: string;
    }
  ): Promise<DatabaseView> {
    const view = this.viewRepository.create({
      id: this.generateId(),
      databaseId,
      tenantId: data.createdById,
      name: data.name,
      type: data.type,
      config: data.config,
      order: data.order,
      createdAt: new Date(),
      updatedAt: new Date(),
    });

    await this.viewRepository.save(view);

    // 清除缓存
    await this.clearDatabaseCache(databaseId);

    // 发送事件
    this.eventEmitter.emit('database.changed', {
      databaseId,
      operation: DatabaseOperationType.VIEW_CREATE,
      data: { view },
      userId: data.createdById,
      timestamp: new Date(),
    } as DatabaseChangeEvent);

    return view;
  }

  /**
   * 计算公式字段
   */
  async calculateFormula(
    rowId: string,
    formulaField: DatabaseField
  ): Promise<any> {
    // 获取行的所有单元格
    const row = await this.rowRepository.findOne({
      where: { id: rowId },
      relations: ['cells'],
    });

    if (!row) {
      throw new Error('Row not found');
    }

    // 构建上下文
    const context: Record<string, any> = {};
    for (const cell of row.cells) {
      const field = await this.fieldRepository.findOne({
        where: { id: cell.fieldId },
      });
      if (field) {
        context[field.name] = cell.value;
      }
    }

    // 执行公式
    try {
      // 简化实现
      const formula = formulaField.config.formula || '';
      // eslint-disable-next-line no-new-func
      const fn = new Function('context', `return ${formula}`);
      return fn(context);
    } catch (error) {
      this.logger.error('Failed to calculate formula', error);
      return null;
    }
  }

  /**
   * 聚合数据
   */
  async aggregateData(
    databaseId: string,
    aggregation: {
      fieldId: string;
      operation: 'sum' | 'avg' | 'count' | 'min' | 'max';
      groupBy?: string;
    }
  ): Promise<any> {
    const queryBuilder = this.rowRepository
      .createQueryBuilder('row')
      .where('row.databaseId = :databaseId', { databaseId })
      .leftJoin('row.cells', 'cell', 'cell.fieldId = :fieldId', {
        fieldId: aggregation.fieldId,
      });

    switch (aggregation.operation) {
      case 'sum':
        return queryBuilder
          .select('SUM(CAST(cell.value AS NUMERIC))', 'sum')
          .getRawOne();
      case 'avg':
        return queryBuilder
          .select('AVG(CAST(cell.value AS NUMERIC))', 'avg')
          .getRawOne();
      case 'count':
        return queryBuilder.select('COUNT(*)', 'count').getRawOne();
      case 'min':
        return queryBuilder
          .select('MIN(CAST(cell.value AS NUMERIC))', 'min')
          .getRawOne();
      case 'max':
        return queryBuilder
          .select('MAX(CAST(cell.value AS NUMERIC))', 'max')
          .getRawOne();
      default:
        throw new Error(`Unknown aggregation: ${aggregation.operation}`);
    }
  }

  /**
   * 导入数据
   */
  async importData(
    databaseId: string,
    data: Array<Record<string, any>>,
    options: {
      createFields?: boolean;
      batchSize?: number;
    } = {}
  ): Promise<{
    imported: number;
    failed: number;
    errors: Array<{ row: number; error: string }>;
  }> {
    const batchSize = options.batchSize || 100;
    const errors = [];
    let imported = 0;
    let failed = 0;

    // 获取字段映射
    const fields = await this.fieldRepository.find({
      where: { databaseId },
    });

    const fieldMap = new Map<string, DatabaseField>();
    for (const field of fields) {
      fieldMap.set(field.name, field);
    }

    // 分批导入
    for (let i = 0; i < data.length; i += batchSize) {
      const batch = data.slice(i, i + batchSize);

      for (const [rowIndex, row] of batch.entries()) {
        try {
          const cells = [];
          for (const [key, value] of Object.entries(row)) {
            const field = fieldMap.get(key);
            if (field) {
              cells.push({
                fieldId: field.id,
                value,
              });
            } else if (options.createFields) {
              // 创建新字段
              const newField = await this.createField(databaseId, {
                name: key,
                type: FieldTypes.TEXT,
                config: {},
                order: fields.length,
                createdById: 'system',
              });
              fieldMap.set(key, newField);
              cells.push({
                fieldId: newField.id,
                value,
              });
            }
          }

          await this.createRow(databaseId, {
            cells,
            createdById: 'system',
          });

          imported++;
        } catch (error) {
          failed++;
          errors.push({
            row: i + rowIndex,
            error: error.message,
          });
        }
      }
    }

    return { imported, failed, errors };
  }

  /**
   * 导出数据
   */
  async exportData(
    databaseId: string,
    format: 'json' | 'csv' = 'json'
  ): Promise<string> {
    const queryResult = await this.queryDatabase({ databaseId });

    if (format === 'json') {
      return JSON.stringify(queryResult.rows, null, 2);
    } else if (format === 'csv') {
      // 构建CSV
      const headers = queryResult.fields.map(f => f.name);
      const rows = queryResult.rows.map(row => {
        return queryResult.fields.map(field => {
          const cell = row.cells.find(c => c.fieldId === field.id);
          return cell?.value || '';
        });
      });

      const csv = [headers, ...rows]
        .map(row => row.map(cell => `"${cell}"`).join(','))
        .join('\n');

      return csv;
    }

    throw new Error(`Unknown format: ${format}`);
  }

  /**
   * 清除数据库缓存
   */
  private async clearDatabaseCache(databaseId: string): Promise<void> {
    await this.redis.del(`database:${databaseId}`);
  }

  /**
   * 生成ID
   */
  private generateId(): string {
    return `${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
}