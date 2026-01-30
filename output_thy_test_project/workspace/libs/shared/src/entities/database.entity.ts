import {
  Entity,
  PrimaryColumn,
  Column,
  CreateDateColumn,
  UpdateDateColumn,
  OneToMany,
  Index,
} from 'typeorm';
import { DatabaseField } from './database-field.entity';
import { DatabaseView } from './database-view.entity';
import { DatabaseRow } from './database-row.entity';

/**
 * 字段类型枚举
 */
export enum FieldTypes {
  TEXT = 'text',
  NUMBER = 'number',
  SELECT = 'select',
  MULTI_SELECT = 'multi_select',
  DATE = 'date',
  PERSON = 'person',
  FILES = 'files',
  CHECKBOX = 'checkbox',
  URL = 'url',
  EMAIL = 'email',
  PHONE = 'phone',
  FORMULA = 'formula',
  RELATION = 'relation',
  ROLLUP = 'rollup',
  CREATED_TIME = 'created_time',
  CREATED_BY = 'created_by',
  LAST_EDITED_TIME = 'last_edited_time',
  LAST_EDITED_BY = 'last_edited_by',
  AUTO_INCREMENT = 'auto_increment',
  PROGRESS = 'progress',
  RATING = 'rating',
  COUNT = 'count',
}

/**
 * 视图类型枚举
 */
export enum ViewTypes {
  TABLE = 'table',
  BOARD = 'board',
  LIST = 'list',
  CALENDAR = 'calendar',
  GALLERY = 'gallery',
  TIMELINE = 'timeline',
  GANTT = 'gantt',
  FORM = 'form',
  KANBAN = 'kanban',
}

/**
 * 数据库实体
 * 表示 Notion 风格的数据库/表格
 */
@Entity('databases')
@Index(['tenantId', 'deletedAt'])
export class Database {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column()
  title: string;

  @Column({ nullable: true })
  description: string;

  @Column({ nullable: true })
  icon: string;

  @Column({ name: 'cover_url', nullable: true })
  coverUrl: string;

  @Column({ name: 'parent_id', nullable: true })
  parentId: string;

  @Column({ name: 'created_by_id' })
  createdById: string;

  @Column({ type: 'json', nullable: true })
  properties: Record<string, any>;

  @OneToMany(() => DatabaseField, field => field.database)
  fields: DatabaseField[];

  @OneToMany(() => DatabaseView, view => view.database)
  views: DatabaseView[];

  @OneToMany(() => DatabaseRow, row => row.database)
  rows: DatabaseRow[];

  @Column({ type: 'json', nullable: true })
  tags: string[];

  @Column({ name: 'is_template', default: false })
  isTemplate: boolean;

  @Column({ name: 'archived', default: false })
  archived: boolean;

  @Column({ name: 'archived_at', nullable: true })
  archivedAt: Date;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 数据库字段实体
 */
@Entity('database_fields')
@Index(['databaseId', 'deletedAt'])
export class DatabaseField {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'database_id' })
  databaseId: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column()
  name: string;

  @Column({
    type: 'enum',
    enum: FieldTypes,
    default: FieldTypes.TEXT,
  })
  type: FieldTypes;

  @Column({ type: 'json' })
  config: {
    // Select/Multi-select 配置
    options?: Array<{
      id: string;
      name: string;
      color: string;
      order: number;
    }>;
    // Relation 配置
    relationDatabaseId?: string;
    relationPropertyId?: string;
    // Formula 配置
    formula?: string;
    expression?: string;
    // Rollup 配置
    rollupPropertyId?: string;
    rollupRelationPropertyId?: string;
    relationDatabaseId?: string;
    // 其他配置
    defaultValue?: any;
    required?: boolean;
    unique?: boolean;
    min?: number;
    max?: number;
    format?: string;
  };

  @Column()
  order: number;

  @Column({ name: 'is_system', default: false })
  isSystem: boolean;

  @Column({ name: 'is_hidden', default: false })
  isHidden: boolean;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 数据库视图实体
 */
@Entity('database_views')
@Index(['databaseId', 'deletedAt'])
export class DatabaseView {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'database_id' })
  databaseId: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column()
  name: string;

  @Column({
    type: 'enum',
    enum: ViewTypes,
    default: ViewTypes.TABLE,
  })
  type: ViewTypes;

  @Column({ type: 'json' })
  config: {
    // Table 视图配置
    columns?: Array<{
      fieldId: string;
      visible: boolean;
      width: number;
      order: number;
    }>;
    // Board 视图配置
    groupBy?: string;
    cardProperties?: string[];
    coverImageProperty?: string;
    // Calendar 视图配置
    dateProperty?: string;
    // List 视图配置
    showIcon?: boolean;
    // 公共配置
    filter?: Array<{
      fieldId: string;
      operator: string;
      value: any;
    }>;
    sort?: Array<{
      fieldId: string;
      direction: 'asc' | 'desc';
    }>;
  };

  @Column()
  order: number;

  @Column({ name: 'is_default', default: false })
  isDefault: boolean;

  @Column({ name: 'is_public', default: false })
  isPublic: boolean;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 数据库行实体
 */
@Entity('database_rows')
@Index(['databaseId', 'deletedAt'])
export class DatabaseRow {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'database_id' })
  databaseId: string;

  @Column({ name: 'created_by_id' })
  createdById: string;

  @Column({ name: 'updated_by_id', nullable: true })
  updatedById: string;

  @Column({ name: 'archived', default: false })
  archived: boolean;

  @Column({ name: 'archived_at', nullable: true })
  archivedAt: Date;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 单元格实体
 */
@Entity('database_cells')
@Index(['rowId', 'fieldId'], { unique: true })
export class DatabaseCell {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'row_id' })
  rowId: string;

  @Column({ name: 'field_id' })
  fieldId: string;

  @Column({ type: 'json' })
  value: any;

  @Column({ type: 'json', nullable: true })
  displayValue: any;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}