import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn } from 'typeorm';

/**
 * Block实体
 * 文档的基本构建单元，支持嵌套和多种类型
 * 使用MongoDB存储以获得更好的灵活性
 */
@Entity('blocks')
export class Block {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'uuid' })
  documentId: string;

  @Column({ type: 'uuid', nullable: true })
  parentId: string;

  @Column({ type: 'int' })
  position: number;

  @Column({
    type: 'enum',
    enum: [
      'paragraph',
      'heading1', 'heading2', 'heading3',
      'bulletList', 'numberedList', 'todoList',
      'quote', 'code', 'divider',
      'table', 'database',
      'image', 'video', 'file',
      'callout', 'toggle', 'syncBlock',
      'embed', 'bookmark', 'equation',
      'mention', 'comment', 'reaction'
    ]
  })
  type: string;

  @Column({ type: 'jsonb', default: {} })
  content: any;

  @Column({ type: 'jsonb', default: {} })
  properties: {
    color?: string;
    backgroundColor?: string;
    textAlign?: 'left' | 'center' | 'right';
    checked?: boolean;
    language?: string;
    url?: string;
    caption?: string;
  };

  @Column({ type: 'simple-array', default: [] })
  children: string[];

  @Column({ type: 'jsonb', default: [] })
  permissions: Array<{
    userId: string;
    level: 'read' | 'edit';
  }>;

  @Column({ type: 'jsonb', default: {} })
  metadata: {
    createdBy: string;
    updatedBy: string;
    version: number;
    deletedAt?: Date;
    locked?: boolean;
    lockReason?: string;
  };

  @CreateDateColumn({ type: 'timestamp' })
  createdAt: Date;

  @UpdateDateColumn({ type: 'timestamp' })
  updatedAt: Date;
}

/**
 * 文本内容格式
 */
export interface TextContent {
  text: string;
  bold?: boolean;
  italic?: boolean;
  underline?: boolean;
  strikeThrough?: boolean;
  code?: boolean;
  color?: string;
  backgroundColor?: string;
  link?: string;
  mention?: {
    type: 'user' | 'document' | 'database';
    id: string;
    text: string;
  };
}

/**
 * 表格Block内容
 */
export interface TableContent {
  rows: Array<{
    id: string;
    cells: Array<{
      blockId: string;
    }>;
  }>;
  columns: Array<{
    id: string;
    type: 'text' | 'number' | 'select' | 'multiSelect' | 'date' | 'person';
    name: string;
    width?: number;
  }>;
  withHeaderRow: boolean;
}

/**
 * 数据库Block内容
 */
export interface DatabaseContent {
  title: string;
  description?: string;
  schema: {
    properties: Array<{
      id: string;
      name: string;
      type: 'title' | 'text' | 'number' | 'select' | 'multiSelect' | 'date' | 
            'person' | 'files' | 'checkbox' | 'url' | 'email' | 'phone' | 
            'formula' | 'relation' | 'rollup' | 'createdTime' | 'createdBy' | 
            'lastEditedTime' | 'lastEditedBy';
      config: any;
    }>;
    relations: Array<{
      id: string;
      from: {
        databaseId: string;
        propertyId: string;
      };
      to: {
        databaseId: string;
        propertyId: string;
      };
      type: 'oneToOne' | 'oneToMany' | 'manyToMany';
    }>;
  };
  views: Array<{
    id: string;
    name: string;
    type: 'table' | 'board' | 'calendar' | 'list' | 'gallery';
    sort?: Array<{
      propertyId: string;
      direction: 'asc' | 'desc';
    }>;
    filter?: Array<{
      propertyId: string;
      operator: string;
      value: any;
      condition?: 'and' | 'or';
    }>;
    groupBy?: string;
    properties: Record<string, {
      visible: boolean;
      width?: number;
    }>;
  }>;
  data: Array<{
    id: string;
    values: Record<string, any>;
    createdBy: string;
    createdAt: Date;
    updatedBy: string;
    updatedAt: Date;
    archived: boolean;
  }>;
}