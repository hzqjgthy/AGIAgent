import {
  Entity,
  PrimaryColumn,
  Column,
  CreateDateColumn,
  UpdateDateColumn,
  OneToMany,
  Index,
  ManyToOne,
  JoinColumn,
} from 'typeorm';
import { Block } from './block.entity';

/**
 * 文档实体
 * 基于 Block 模型的文档系统
 */
@Entity('documents')
@Index(['tenantId', 'deletedAt'])
@Index(['parentId', 'deletedAt'])
export class Document {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'tenant_id' })
  tenantId: string;

  @Column({ name: 'parent_id', nullable: true })
  parentId: string;

  @Column()
  title: string;

  @Column({ type: 'text', nullable: true })
  content: string;

  @Column({ name: 'icon_url', nullable: true })
  iconUrl: string;

  @Column({ name: 'cover_url', nullable: true })
  coverUrl: string;

  @Column({ name: 'created_by_id' })
  createdById: string;

  @Column({ name: 'updated_by_id', nullable: true })
  updatedById: string;

  @Column({ name: 'owned_by_id' })
  ownedById: string;

  @Column({ name: 'is_template', default: false })
  isTemplate: boolean;

  @Column({ name: 'template_id', nullable: true })
  templateId: string;

  @Column({ type: 'json', nullable: true })
  properties: {
    locked?: boolean;
    lockedBy?: string;
    lockedAt?: Date;
    published?: boolean;
    publishedAt?: Date;
    version?: number;
    language?: string;
  };

  @Column({ type: 'json', nullable: true })
  permissions: {
    public?: boolean;
    anyoneCanEdit?: boolean;
    anyoneCanComment?: boolean;
  };

  @Column({ type: 'json', nullable: true })
  tags: string[];

  @Column({ name: 'archived', default: false })
  archived: boolean;

  @Column({ name: 'archived_at', nullable: true })
  archivedAt: Date;

  @Column({ name: 'in_trash', default: false })
  inTrash: boolean;

  @Column({ name: 'trashed_at', nullable: true })
  trashedAt: Date;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @OneToMany(() => Block, block => block.document)
  blocks: Block[];

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 块类型枚举
 */
export enum BlockType {
  // 基础块
  TEXT = 'text',
  HEADING1 = 'heading1',
  HEADING2 = 'heading2',
  HEADING3 = 'heading3',
  PARAGRAPH = 'paragraph',
  
  // 列表
  BULLETED_LIST = 'bulleted_list',
  NUMBERED_LIST = 'numbered_list',
  TODO = 'todo',
  TOGGLE = 'toggle',
  
  // 媒体
  IMAGE = 'image',
  VIDEO = 'video',
  FILE = 'file',
  AUDIO = 'audio',
  EMBED = 'embed',
  
  // 代码
  CODE = 'code',
  CODE_SYNNTAX = 'code_syntax',
  CALLOUT = 'callout',
  QUOTE = 'quote',
  
  // 结构
  DIVIDER = 'divider',
  COLUMN = 'column',
  COLUMN_LIST = 'column_list',
  
  // 数据库
  TABLE = 'table',
  TABLE_OF_CONTENTS = 'table_of_contents',
  DATABASE = 'database',
  
  // 任务
  TASK = 'task',
  SUBTASK = 'subtask',
  
  // 引用
  LINK = 'link',
  BOOKMARK = 'bookmark',
  
  // 其他
  SYNCED_BLOCK = 'synced_block',
  TEMPLATE = 'template',
  BREADCRUMB = 'breadcrumb',
}

/**
 * 块实体
 * CRDT的核心单位
 */
@Entity('blocks')
@Index(['documentId', 'deletedAt'])
@Index(['parentId', 'deletedAt'])
export class Block {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'document_id' })
  documentId: string;

  @Column({ name: 'parent_id', nullable: true })
  parentId: string;

  @Column({
    type: 'enum',
    enum: BlockType,
    default: BlockType.TEXT,
  })
  type: BlockType;

  @Column({ type: 'json' })
  content: {
    // 文本内容
    text?: string;
    // 富文本（带格式）
    richText?: Array<{
      type: 'text' | 'mention' | 'equation';
      text?: string;
      bold?: boolean;
      italic?: boolean;
      underline?: boolean;
      strikethrough?: boolean;
      code?: boolean;
      color?: string;
      link?: string;
      mention?: {
        type: 'user' | 'page' | 'database';
        id: string;
      };
    }>;
    // 代码
    code?: string;
    language?: string;
    // 图片/文件
    url?: string;
    caption?: string;
    width?: number;
    height?: number;
    // 嵌入
    embedUrl?: string;
    // 待办事项
    checked?: boolean;
    // 任务
    assignee?: string;
    dueDate?: Date;
    priority?: 'low' | 'medium' | 'high';
    // 数据库
    databaseId?: string;
    viewId?: string;
    // 其他属性
    properties?: Record<string, any>;
  };

  @Column({ type: 'json' })
  properties: {
    // 通用属性
    align?: 'left' | 'center' | 'right';
    bgColor?: string;
    textColor?: string;
    // 列表
    checked?: boolean;
    // 列
    children?: string[];
    // 同步块
    syncedFrom?: string;
    // 模板
    templateId?: string;
  };

  // CRDT 相关字段
  @Column({ type: 'json' })
  crdt: {
    // Lamport 时钟
    lamportClock: number;
    // 副本 ID
    replicaId: string;
    // 父 ID
    parentId: string;
    // 之前的兄弟节点 ID
    prevSiblingId: string;
    // 下一个兄弟节点 ID
    nextSiblingId: string;
    // 创建时间戳
    createdAt: number;
    // 删除标记
    deleted: boolean;
    // 版本向量
    versionVector: Map<string, number>;
  };

  @Column({ name: 'created_by_id' })
  createdById: string;

  @Column({ name: 'updated_by_id', nullable: true })
  updatedById: string;

  @Column({ name: 'order', default: 0 })
  order: number;

  @Column({ name: 'depth', default: 0 })
  depth: number;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 文档版本实体
 * 用于版本控制和回滚
 */
@Entity('document_versions')
@Index(['documentId', 'createdAt'])
export class DocumentVersion {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'document_id' })
  documentId: string;

  @Column({ name: 'version_number' })
  versionNumber: number;

  @Column({ name: 'created_by_id' })
  createdById: string;

  @Column({ type: 'text' })
  snapshot: string; // JSON 字符串，存储完整状态

  @Column({ type: 'text', nullable: true })
  patch: string; // JSON Patch 或 OT 操作

  @Column({ name: 'change_description', nullable: true })
  changeDescription: string;

  @Column({ name: 'is_auto', default: false })
  isAuto: boolean;

  @Column({ name: 'file_size' })
  fileSize: number;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}

/**
 * 文档评论实体
 */
@Entity('document_comments')
@Index(['documentId', 'deletedAt'])
@Index(['blockId', 'deletedAt'])
export class DocumentComment {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'document_id' })
  documentId: string;

  @Column({ name: 'block_id', nullable: true })
  blockId: string;

  @Column({ name: 'parent_id', nullable: true })
  parentId: string;

  @Column({ type: 'text' })
  content: string;

  @Column({ type: 'json', nullable: true })
  selection: {
    anchorId: string;
    focusId: string;
    anchorOffset: number;
    focusOffset: number;
  };

  @Column({ name: 'created_by_id' })
  createdById: string;

  @Column({ name: 'resolved', default: false })
  resolved: boolean;

  @Column({ name: 'resolved_by_id', nullable: true })
  resolvedById: string;

  @Column({ name: 'resolved_at', nullable: true })
  resolvedAt: Date;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}

/**
 * 文档分享实体
 */
@Entity('document_shares')
@Index(['documentId', 'deletedAt'])
@Index(['shareToken'])
export class DocumentShare {
  @PrimaryColumn()
  id: string;

  @Column({ name: 'document_id' })
  documentId: string;

  @Column({ name: 'created_by_id' })
  createdById: string;

  @Column({ name: 'share_token' })
  shareToken: string;

  @Column({
    type: 'enum',
    enum: ['view', 'comment', 'edit'],
    default: 'view',
  })
  permission: 'view' | 'comment' | 'edit';

  @Column({ name: 'expires_at', nullable: true })
  expiresAt: Date;

  @Column({ name: 'password_hash', nullable: true })
  passwordHash: string;

  @Column({ name: 'allow_download', default: true })
  allowDownload: boolean;

  @Column({ name: 'view_count', default: 0 })
  viewCount: number;

  @Column({ name: 'last_viewed_at', nullable: true })
  lastViewedAt: Date;

  @Column({ name: 'deleted_at', nullable: true })
  deletedAt: Date;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}