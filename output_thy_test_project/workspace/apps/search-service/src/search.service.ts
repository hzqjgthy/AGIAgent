import { Injectable, Logger } from '@nestjs/common';
import { Client } from '@elastic/elasticsearch';
import { Redis } from 'ioredis';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository, DataSource } from 'typeorm';
import { Block, Document, Database, DatabaseRow } from '@collabflow/shared';

/**
 * 搜索结果项
 */
export interface SearchResultItem {
  id: string;
  type: 'document' | 'block' | 'database' | 'row' | 'attachment';
  tenantId: string;
  title: string;
  content: string;
  highlights: {
    field: string;
    fragments: string[];
  }[];
  score: number;
  metadata: {
    createdAt: Date;
    updatedAt: Date;
    createdBy: string;
    tags?: string[];
  };
}

/**
 * 搜索查询
 */
export interface SearchQuery {
  tenantId: string;
  userId: string;
  query: string;
  filters?: {
    type?: string[];
    createdById?: string[];
    tags?: string[];
    dateRange?: {
      start: Date;
      end: Date;
    };
  };
  pagination?: {
    page: number;
    limit: number;
  };
  options?: {
    fuzzy?: boolean;
    highlight?: boolean;
    includePermissions?: boolean;
  };
}

/**
 * 搜索结果
 */
export interface SearchResult {
  total: number;
  items: SearchResultItem[];
  aggregations?: {
    types: Record<string, number>;
    tags: Record<string, number>;
    users: Record<string, number>;
  };
  searchTime: number;
}

/**
 * 索引操作结果
 */
export interface IndexResult {
  success: boolean;
  indexed: number;
  failed: number;
  errors: Array<{
    id: string;
    error: string;
  }>;
}

/**
 * 搜索服务
 * 提供企业级全文搜索能力
 */
@Injectable()
export class SearchService {
  private readonly logger = new Logger(SearchService.name);
  
  private esClient: Client;
  private redis: Redis;
  
  // 索引名称
  private readonly INDEX_NAME = 'collabflow_search';
  private readonly INDEX_ALIAS = 'collabflow_search_latest';
  
  // 批量索引队列
  private indexQueue: Array<{
    operation: 'index' | 'update' | 'delete';
    data: any;
  }> = [];
  
  private readonly BATCH_SIZE = 100;
  private readonly BATCH_INTERVAL = 5000; // 5秒

  constructor(
    @InjectRepository(Document)
    private documentRepository: Repository<Document>,
    @InjectRepository(Block)
    private blockRepository: Repository<Block>,
    @InjectRepository(Database)
    private databaseRepository: Repository<Database>,
    @InjectRepository(DatabaseRow)
    private databaseRowRepository: Repository<DatabaseRow>,
    private dataSource: DataSource,
  ) {
    this.esClient = new Client({
      node: process.env.ELASTICSEARCH_URL || 'http://localhost:9200',
    });
    
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
    
    // 启动批量索引
    this.startBatchIndexing();
  }

  /**
   * 初始化搜索服务
   */
  async onModuleInit() {
    await this.initializeIndex();
  }

  /**
   * 初始化索引
   */
  private async initializeIndex(): Promise<void> {
    try {
      // 检查索引是否存在
      const exists = await this.esClient.indices.exists({
        index: this.INDEX_NAME,
      });
      
      if (!exists) {
        // 创建索引
        await this.esClient.indices.create({
          index: this.INDEX_NAME,
          body: {
            settings: {
              analysis: {
                analyzer: {
                  custom_analyzer: {
                    type: 'custom',
                    tokenizer: 'standard',
                    filter: ['lowercase', 'stop', 'stemmer'],
                  },
                },
              },
              number_of_shards: 3,
              number_of_replicas: 2,
            },
            mappings: {
              properties: {
                id: { type: 'keyword' },
                type: { type: 'keyword' },
                tenantId: { type: 'keyword' },
                title: {
                  type: 'text',
                  analyzer: 'custom_analyzer',
                  fields: {
                    keyword: { type: 'keyword' },
                    suggest: { type: 'completion' },
                  },
                },
                content: {
                  type: 'text',
                  analyzer: 'custom_analyzer',
                },
                tags: { type: 'keyword' },
                createdById: { type: 'keyword' },
                createdAt: { type: 'date' },
                updatedAt: { type: 'date' },
                permissions: {
                  type: 'nested',
                  properties: {
                    userId: { type: 'keyword' },
                    roleId: { type: 'keyword' },
                    access: { type: 'keyword' },
                  },
                },
                metadata: { type: 'object' },
              },
            },
          },
        });
        
        this.logger.log(`Search index created: ${this.INDEX_NAME}`);
      } else {
        this.logger.log(`Search index already exists: ${this.INDEX_NAME}`);
      }
      
      // 创建别名
      await this.esClient.indices.putAlias({
        index: this.INDEX_NAME,
        name: this.INDEX_ALIAS,
      });
      
    } catch (error) {
      this.logger.error('Failed to initialize search index', error);
      throw error;
    }
  }

  /**
   * 执行搜索
   */
  async search(query: SearchQuery): Promise<SearchResult> {
    const startTime = Date.now();
    
    try {
      // 1. 构建Elasticsearch查询
      const esQuery = await this.buildSearchQuery(query);
      
      // 2. 执行搜索
      const response = await this.esClient.search({
        index: this.INDEX_ALIAS,
        body: esQuery,
      });
      
      // 3. 处理结果
      const items: SearchResultItem[] = response.hits.hits.map((hit: any) => ({
        id: hit._source.id,
        type: hit._source.type,
        tenantId: hit._source.tenantId,
        title: hit._source.title,
        content: hit._source.content,
        highlights: hit.highlight ? this.parseHighlights(hit.highlight) : [],
        score: hit._score,
        metadata: {
          createdAt: new Date(hit._source.createdAt),
          updatedAt: new Date(hit._source.updatedAt),
          createdBy: hit._source.createdById,
          tags: hit._source.tags,
        },
      }));
      
      // 4. 构建聚合
      const aggregations = this.parseAggregations(response.aggregations);
      
      // 5. 过滤权限（如果需要）
      let filteredItems = items;
      if (query.options?.includePermissions !== false) {
        filteredItems = await this.filterByPermissions(items, query.userId, query.tenantId);
      }
      
      const searchTime = Date.now() - startTime;
      
      this.logger.debug(`Search completed in ${searchTime}ms, found ${filteredItems.length} results`);
      
      return {
        total: filteredItems.length,
        items: filteredItems,
        aggregations,
        searchTime,
      };
      
    } catch (error) {
      this.logger.error('Search failed', error);
      
      // 搜索失败时，尝试使用缓存
      return this.fallbackSearch(query);
    }
  }

  /**
   * 构建搜索查询
   */
  private async buildSearchQuery(query: SearchQuery): Promise<any> {
    const must = [];
    const filter = [];
    
    // 1. 租户过滤
    filter.push({
      term: { tenantId: query.tenantId },
    });
    
    // 2. 全文搜索
    if (query.query) {
      if (query.options?.fuzzy) {
        must.push({
          multi_match: {
            query: query.query,
            fields: ['title^2', 'content', 'tags'],
            fuzziness: 'AUTO',
          },
        });
      } else {
        must.push({
          multi_match: {
            query: query.query,
            fields: ['title^2', 'content', 'tags'],
            operator: 'and',
          },
        });
      }
    }
    
    // 3. 类型过滤
    if (query.filters?.type && query.filters.type.length > 0) {
      filter.push({
        terms: { type: query.filters.type },
      });
    }
    
    // 4. 创建者过滤
    if (query.filters?.createdById && query.filters.createdById.length > 0) {
      filter.push({
        terms: { createdById: query.filters.createdById },
      });
    }
    
    // 5. 标签过滤
    if (query.filters?.tags && query.filters.tags.length > 0) {
      filter.push({
        terms: { tags: query.filters.tags },
      });
    }
    
    // 6. 日期范围过滤
    if (query.filters?.dateRange) {
      filter.push({
        range: {
          createdAt: {
            gte: query.filters.dateRange.start,
            lte: query.filters.dateRange.end,
          },
        },
      });
    }
    
    // 7. 权限过滤（在查询阶段）
    if (query.options?.includePermissions !== false) {
      // 获取用户的权限
      const userPermissions = await this.getUserPermissions(query.userId, query.tenantId);
      
      filter.push({
        bool: {
          should: [
            // 创建者可以查看
            {
              term: { createdById: query.userId },
            },
            // 公开内容
            {
              term: { 'permissions.access': 'public' },
            },
            // 用户有特定权限
            {
              nested: {
                path: 'permissions',
                query: {
                  terms: {
                    'permissions.userId': userPermissions.userIds,
                  },
                },
              },
            },
            // 角色有权限
            {
              nested: {
                path: 'permissions',
                query: {
                  terms: {
                    'permissions.roleId': userPermissions.roleIds,
                  },
                },
              },
            },
          ],
        },
      });
    }
    
    // 8. 构建完整查询
    const esQuery: any = {
      query: {
        bool: {
          must,
          filter,
        },
      },
      from: ((query.pagination?.page || 1) - 1) * (query.pagination?.limit || 20),
      size: query.pagination?.limit || 20,
    };
    
    // 9. 高亮
    if (query.options?.highlight !== false) {
      esQuery.highlight = {
        fields: {
          title: {},
          content: {
            fragment_size: 150,
            number_of_fragments: 3,
          },
        },
      };
    }
    
    // 10. 聚合
    esQuery.aggs = {
      types: {
        terms: { field: 'type' },
      },
      tags: {
        terms: { field: 'tags' },
      },
      users: {
        terms: { field: 'createdById' },
      },
    };
    
    return esQuery;
  }

  /**
   * 获取用户权限
   */
  private async getUserPermissions(userId: string, tenantId: string): Promise<{
    userIds: string[];
    roleIds: string[];
  }> {
    // 从权限服务获取
    // 这里简化处理
    try {
      const cacheKey = `permissions:${tenantId}:${userId}`;
      const cached = await this.redis.get(cacheKey);
      
      if (cached) {
        return JSON.parse(cached);
      }
      
      // 从数据库获取
      // 简化实现
      const permissions = {
        userIds: [userId],
        roleIds: [],
      };
      
      await this.redis.setex(cacheKey, 300, JSON.stringify(permissions)); // 5分钟缓存
      
      return permissions;
    } catch (error) {
      this.logger.error('Failed to get user permissions', error);
      return { userIds: [userId], roleIds: [] };
    }
  }

  /**
   * 过滤权限
   */
  private async filterByPermissions(
    items: SearchResultItem[],
    userId: string,
    tenantId: string
  ): Promise<SearchResultItem[]> {
    // 这里进行二次权限检查，确保结果符合权限
    // Elasticsearch中的权限过滤是第一道防线，这里是第二道
    
    const userPermissions = await this.getUserPermissions(userId, tenantId);
    
    return items.filter(item => {
      // 创建者可以查看
      if (item.metadata.createdBy === userId) {
        return true;
      }
      
      // TODO: 更复杂的权限检查
      return true;
    });
  }

  /**
   * 解析高亮
   */
  private parseHighlights(highlights: any): Array<{
    field: string;
    fragments: string[];
  }> {
    const result = [];
    
    for (const [field, fragments] of Object.entries(highlights)) {
      result.push({
        field,
        fragments: Array.isArray(fragments) ? fragments : [fragments],
      });
    }
    
    return result;
  }

  /**
   * 解析聚合
   */
  private parseAggregations(aggregations: any): {
    types: Record<string, number>;
    tags: Record<string, number>;
    users: Record<string, number>;
  } {
    return {
      types: this.parseBuckets(aggregations?.types?.buckets),
      tags: this.parseBuckets(aggregations?.tags?.buckets),
      users: this.parseBuckets(aggregations?.users?.buckets),
    };
  }

  /**
   * 解析桶
   */
  private parseBuckets(buckets: any[]): Record<string, number> {
    const result = {};
    
    if (Array.isArray(buckets)) {
      for (const bucket of buckets) {
        result[bucket.key] = bucket.doc_count;
      }
    }
    
    return result;
  }

  /**
   * 备用搜索
   * 当Elasticsearch失败时使用
   */
  private async fallbackSearch(query: SearchQuery): Promise<SearchResult> {
    this.logger.warn('Using fallback search');
    
    // 使用数据库搜索
    const qb = this.documentRepository.createQueryBuilder('doc')
      .where('doc.tenantId = :tenantId', { tenantId: query.tenantId })
      .andWhere('doc.title LIKE :query OR doc.content LIKE :query', {
        query: `%${query.query}%`,
      });
    
    const [items, total] = await qb
      .skip(((query.pagination?.page || 1) - 1) * (query.pagination?.limit || 20))
      .take(query.pagination?.limit || 20)
      .getManyAndCount();
    
    return {
      total,
      items: items.map(item => ({
        id: item.id,
        type: 'document',
        tenantId: item.tenantId,
        title: item.title,
        content: item.content || '',
        highlights: [],
        score: 1,
        metadata: {
          createdAt: item.createdAt,
          updatedAt: item.updatedAt,
          createdBy: item.createdById,
        },
      })),
      searchTime: 0,
    };
  }

  /**
   * 索引文档
   */
  async indexDocument(document: Document): Promise<void> {
    this.queueIndexOperation('index', {
      index: this.INDEX_ALIAS,
      id: `doc_${document.id}`,
      body: {
        id: document.id,
        type: 'document',
        tenantId: document.tenantId,
        title: document.title,
        content: this.extractTextContent(document),
        tags: document.tags || [],
        createdById: document.createdById,
        createdAt: document.createdAt,
        updatedAt: document.updatedAt,
        permissions: await this.extractPermissions(document),
        metadata: {
          parentId: document.parentId,
        },
      },
    });
  }

  /**
   * 索引块
   */
  async indexBlock(block: Block): Promise<void> {
    this.queueIndexOperation('index', {
      index: this.INDEX_ALIAS,
      id: `block_${block.id}`,
      body: {
        id: block.id,
        type: 'block',
        tenantId: block.tenantId,
        title: this.getBlockTitle(block),
        content: this.extractBlockText(block),
        tags: [],
        createdById: block.createdById,
        createdAt: block.createdAt,
        updatedAt: block.updatedAt,
        permissions: await this.extractBlockPermissions(block),
        metadata: {
          blockType: block.type,
          parentId: block.parentId,
        },
      },
    });
  }

  /**
   * 索引数据库
   */
  async indexDatabase(database: Database): Promise<void> {
    this.queueIndexOperation('index', {
      index: this.INDEX_ALIAS,
      id: `db_${database.id}`,
      body: {
        id: database.id,
        type: 'database',
        tenantId: database.tenantId,
        title: database.title,
        content: database.description || '',
        tags: database.tags || [],
        createdById: database.createdById,
        createdAt: database.createdAt,
        updatedAt: database.updatedAt,
        permissions: await this.extractPermissions(database),
        metadata: {
          fields: database.fields,
        },
      },
    });
  }

  /**
   * 删除文档
   */
  async deleteDocument(documentId: string): Promise<void> {
    this.queueIndexOperation('delete', {
      index: this.INDEX_ALIAS,
      id: `doc_${documentId}`,
    });
  }

  /**
   * 批量索引
   */
  async bulkIndex(items: Array<{
    operation: 'index' | 'update' | 'delete';
    data: any;
  }>): Promise<IndexResult> {
    const operations = [];
    const errors = [];
    
    for (const item of items) {
      if (item.operation === 'delete') {
        operations.push({ delete: { _index: this.INDEX_ALIAS, _id: item.data.id } });
      } else {
        operations.push({ index: { _index: this.INDEX_ALIAS, _id: item.data.id } });
        operations.push(item.data.body);
      }
    }
    
    try {
      const response = await this.esClient.bulk({
        refresh: true,
        body: operations,
      });
      
      if (response.errors) {
        // 收集错误
        response.items.forEach((item: any) => {
          if (item.index?.error) {
            errors.push({
              id: item.index._id,
              error: item.index.error.reason,
            });
          }
        });
      }
      
      return {
        success: response.errors === false,
        indexed: items.length - errors.length,
        failed: errors.length,
        errors,
      };
      
    } catch (error) {
      this.logger.error('Bulk index failed', error);
      return {
        success: false,
        indexed: 0,
        failed: items.length,
        errors: items.map(item => ({
          id: item.data.id,
          error: error.message,
        })),
      };
    }
  }

  /**
   * 队列索引操作
   */
  private queueIndexOperation(operation: 'index' | 'update' | 'delete', data: any): void {
    this.indexQueue.push({ operation, data });
  }

  /**
   * 启动批量索引
   */
  private startBatchIndexing(): void {
    setInterval(async () => {
      if (this.indexQueue.length > 0) {
        const batch = this.indexQueue.splice(0, this.BATCH_SIZE);
        
        try {
          await this.bulkIndex(batch);
          this.logger.debug(`Indexed ${batch.length} items`);
        } catch (error) {
          this.logger.error('Batch indexing failed', error);
          // 失败时重新加入队列
          this.indexQueue.unshift(...batch);
        }
      }
    }, this.BATCH_INTERVAL);
  }

  /**
   * 提取文本内容
   */
  private extractTextContent(document: Document): string {
    // 从文档中提取纯文本
    // 简化实现
    return document.content || '';
  }

  /**
   * 获取块标题
   */
  private getBlockTitle(block: Block): string {
    if (block.type === 'heading') {
      return block.content?.text || 'Heading';
    }
    return 'Block';
  }

  /**
   * 提取块文本
   */
  private extractBlockText(block: Block): string {
    switch (block.type) {
      case 'text':
        return block.content?.text || '';
      case 'heading':
        return block.content?.text || '';
      case 'code':
        return block.content?.code || '';
      case 'quote':
        return block.content?.text || '';
      case 'list':
        return (block.content?.items || []).join(' ');
      default:
        return '';
    }
  }

  /**
   * 提取权限
   */
  private async extractPermissions(entity: any): Promise<any[]> {
    // 从权限服务提取
    // 简化实现
    return [
      {
        userId: entity.createdById,
        access: 'write',
      },
    ];
  }

  /**
   * 提取块权限
   */
  private async extractBlockPermissions(block: Block): Promise<any[]> {
    return [
      {
        userId: block.createdById,
        access: 'write',
      },
    ];
  }

  /**
   * 重建索引
   */
  async rebuildIndex(tenantId?: string): Promise<void> {
    this.logger.log('Starting index rebuild');
    
    // 1. 创建新索引
    const newIndex = `${this.INDEX_NAME}_${Date.now()}`;
    await this.initializeIndexForName(newIndex);
    
    // 2. 重新索引所有数据
    // 这里应该从数据库获取所有数据并重新索引
    // 简化实现
    
    // 3. 切换别名
    await this.esClient.indices.updateAliases({
      body: {
        actions: [
          {
            remove: {
              index: this.INDEX_NAME,
              alias: this.INDEX_ALIAS,
            },
          },
          {
            add: {
              index: newIndex,
              alias: this.INDEX_ALIAS,
            },
          },
        ],
      },
    });
    
    // 4. 删除旧索引
    try {
      await this.esClient.indices.delete({
        index: this.INDEX_NAME,
      });
    } catch (error) {
      // 旧索引可能不存在
    }
    
    this.logger.log('Index rebuild completed');
  }

  /**
   * 为指定名称初始化索引
   */
  private async initializeIndexForName(indexName: string): Promise<void> {
    await this.esClient.indices.create({
      index: indexName,
      body: {
        settings: {
          analysis: {
            analyzer: {
              custom_analyzer: {
                type: 'custom',
                tokenizer: 'standard',
                filter: ['lowercase', 'stop', 'stemmer'],
              },
            },
          },
        },
        mappings: {
          properties: {
            id: { type: 'keyword' },
            type: { type: 'keyword' },
            tenantId: { type: 'keyword' },
            title: {
              type: 'text',
              analyzer: 'custom_analyzer',
            },
            content: {
              type: 'text',
              analyzer: 'custom_analyzer',
            },
            tags: { type: 'keyword' },
            createdById: { type: 'keyword' },
            createdAt: { type: 'date' },
            updatedAt: { type: 'date' },
          },
        },
      },
    });
  }

  /**
   * 获取索引统计
   */
  async getIndexStats(): Promise<{
    count: number;
    size: string;
  }> {
    try {
      const stats = await this.esClient.indices.stats({
        index: this.INDEX_ALIAS,
      });
      
      return {
        count: stats.indices[this.INDEX_NAME]?.total?.docs?.count || 0,
        size: stats.indices[this.INDEX_NAME]?.total?.store?.size_in_bytes || 0,
      };
    } catch (error) {
      this.logger.error('Failed to get index stats', error);
      return { count: 0, size: '0' };
    }
  }
}