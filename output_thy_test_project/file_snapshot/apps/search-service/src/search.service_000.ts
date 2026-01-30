import { Injectable, Logger } from '@nestjs/common';
import { Client } from '@elastic/elasticsearch';
import { Redis } from 'ioredis';

/**
 * 搜索索引配置
 */
export interface SearchIndexConfig {
  name: string;
  mappings: Record<string, any>;
  settings: {
    number_of_shards: number;
    number_of_replicas: number;
    analysis?: {
      analyzer: Record<string, any>;
      tokenizer: Record<string, any>;
    };
  };
}

/**
 * 搜索查询
 */
export interface SearchQuery {
  query: string;
  filters: SearchFilter[];
  sort: SortOption[];
  pagination: {
    page: number;
    size: number;
  };
  options: {
    highlight?: boolean;
    aggregations?: string[];
    searchType?: 'match' | 'phrase' | 'prefix' | 'fuzzy';
  };
}

export interface SearchFilter {
  field: string;
  operator: 'eq' | 'ne' | 'gt' | 'gte' | 'lt' | 'lte' | 'in' | 'contains' | 'range';
  value: any;
}

export interface SortOption {
  field: string;
  direction: 'asc' | 'desc';
}

/**
 * 搜索结果
 */
export interface SearchResult<T = any> {
  items: Array<{
    id: string;
    type: string;
    score: number;
    highlight?: Record<string, string[]>;
    source: T;
  }>;
  total: number;
  aggregations?: Record<string, any>;
  pagination: {
    page: number;
    size: number;
    totalPages: number;
  };
  queryId: string;
  executionTime: number;
}

/**
 * 索引文档
 */
export interface IndexDocument {
  id: string;
  tenantId: string;
  type: 'document' | 'block' | 'database' | 'comment' | 'attachment';
  title: string;
  content: string;
  metadata: {
    authorId: string;
    authorName: string;
    documentId?: string;
    parentId?: string;
    tags: string[];
    createdAt: Date;
    updatedAt: Date;
    permissions: string[];
    organizationId?: string;
    attributes: Record<string, any>;
  };
}

/**
 * 搜索服务
 * 提供企业级全文搜索能力
 */
@Injectable()
export class SearchService {
  private readonly logger = new Logger(SearchService.name);
  
  private elasticsearchClient: Client;
  private redis: Redis;
  
  private readonly INDEX_PREFIX = 'collabflow_';
  private readonly INDICES = {
    documents: 'documents',
    blocks: 'blocks',
    databases: 'databases',
    attachments: 'attachments',
  };

  constructor() {
    this.elasticsearchClient = new Client({
      node: process.env.ELASTICSEARCH_URL || 'http://localhost:9200',
    });
    
    this.redis = new Redis({
      host: process.env.REDIS_HOST || 'localhost',
      port: parseInt(process.env.REDIS_PORT || '6379'),
    });
    
    this.initializeIndices();
  }

  /**
   * 初始化索引
   */
  private async initializeIndices(): Promise<void> {
    try {
      await this.createDocumentIndex();
      await this.createBlockIndex();
      await this.createDatabaseIndex();
      await this.createAttachmentIndex();
      
      this.logger.log('Search indices initialized successfully');
    } catch (error) {
      this.logger.error('Failed to initialize search indices', error);
    }
  }

  /**
   * 创建文档索引
   */
  private async createDocumentIndex(): Promise<void> {
    const indexConfig: SearchIndexConfig = {
      name: this.INDEX_PREFIX + this.INDICES.documents,
      mappings: {
        properties: {
          id: { type: 'keyword' },
          tenantId: { type: 'keyword' },
          type: { type: 'keyword' },
          title: {
            type: 'text',
            analyzer: 'standard',
            fields: {
              keyword: { type: 'keyword' },
              suggest: { type: 'completion' },
            },
          },
          content: {
            type: 'text',
            analyzer: 'standard',
          },
          'metadata.authorId': { type: 'keyword' },
          'metadata.authorName': {
            type: 'text',
            fields: {
              keyword: { type: 'keyword' },
            },
          },
          'metadata.documentId': { type: 'keyword' },
          'metadata.parentId': { type: 'keyword' },
          'metadata.tags': { type: 'keyword' },
          'metadata.createdAt': { type: 'date' },
          'metadata.updatedAt': { type: 'date' },
          'metadata.permissions': { type: 'keyword' },
          'metadata.organizationId': { type: 'keyword' },
        },
      },
      settings: {
        number_of_shards: 3,
        number_of_replicas: 2,
        analysis: {
          analyzer: {
            ngram_analyzer: {
              type: 'custom',
              tokenizer: 'ngram_tokenizer',
              filter: ['lowercase'],
            },
          },
          tokenizer: {
            ngram_tokenizer: {
              type: 'ngram',
              min_gram: 2,
              max_gram: 3,
              token_chars: ['letter', 'digit'],
            },
          },
        },
      },
    };

    await this.createIndex(indexConfig);
  }

  /**
   * 创建Block索引
   */
  private async createBlockIndex(): Promise<void> {
    const indexConfig: SearchIndexConfig = {
      name: this.INDEX_PREFIX + this.INDICES.blocks,
      mappings: {
        properties: {
          id: { type: 'keyword' },
          tenantId: { type: 'keyword' },
          type: { type: 'keyword' },
          title: { type: 'text', analyzer: 'standard' },
          content: {
            type: 'text',
            analyzer: 'standard',
            fields: {
              ngram: { type: 'text', analyzer: 'ngram_analyzer' },
            },
          },
          'metadata.documentId': { type: 'keyword' },
          'metadata.blockType': { type: 'keyword' },
          'metadata.permissions': { type: 'keyword' },
          'metadata.organizationId': { type: 'keyword' },
        },
      },
      settings: {
        number_of_shards: 5,
        number_of_replicas: 2,
      },
    };

    await this.createIndex(indexConfig);
  }

  /**
   * 创建数据库索引
   */
  private async createDatabaseIndex(): Promise<void> {
    const indexConfig: SearchIndexConfig = {
      name: this.INDEX_PREFIX + this.INDICES.databases,
      mappings: {
        properties: {
          id: { type: 'keyword' },
          tenantId: { type: 'keyword' },
          type: { type: 'keyword' },
          title: { type: 'text', analyzer: 'standard' },
          content: { type: 'text', analyzer: 'standard' },
          'metadata.databaseId': { type: 'keyword' },
          'metadata.schema': { type: 'object' },
          'metadata.properties': { type: 'object' },
          'metadata.permissions': { type: 'keyword' },
        },
      },
      settings: {
        number_of_shards: 3,
        number_of_replicas: 2,
      },
    };

    await this.createIndex(indexConfig);
  }

  /**
   * 创建附件索引
   */
  private async createAttachmentIndex(): Promise<void> {
    const indexConfig: SearchIndexConfig = {
      name: this.INDEX_PREFIX + this.INDICES.attachments,
      mappings: {
        properties: {
          id: { type: 'keyword' },
          tenantId: { type: 'keyword' },
          type: { type: 'keyword' },
          title: { type: 'text', analyzer: 'standard' },
          content: { type: 'text', analyzer: 'standard' },
          'metadata.fileType': { type: 'keyword' },
          'metadata.fileSize': { type: 'long' },
          'metadata.documentId': { type: 'keyword' },
          'metadata.permissions': { type: 'keyword' },
        },
      },
      settings: {
        number_of_shards: 2,
        number_of_replicas: 1,
      },
    };

    await this.createIndex(indexConfig);
  }

  /**
   * 创建索引
   */
  private async createIndex(config: SearchIndexConfig): Promise<void> {
    const exists = await this.elasticsearchClient.indices.exists({
      index: config.name,
    });

    if (!exists) {
      await this.elasticsearchClient.indices.create({
        index: config.name,
        body: {
          mappings: config.mappings,
          settings: config.settings,
        },
      });
      
      this.logger.log(`Created index: ${config.name}`);
    }
  }

  /**
   * 索引文档
   */
  async indexDocument(document: IndexDocument): Promise<void> {
    const indexName = this.INDEX_PREFIX + this.INDICES[document.type];
    
    try {
      await this.elasticsearchClient.index({
        index: indexName,
        id: document.id,
        body: {
          ...document,
          timestamp: new Date(),
        },
      });
      
      // 更新Redis缓存
      await this.updateSearchCache(document);
      
      this.logger.debug(`Indexed document ${document.id} of type ${document.type}`);
    } catch (error) {
      this.logger.error(`Failed to index document ${document.id}`, error);
      
      // 记录失败以便重试
      await this.recordIndexFailure(document, error);
    }
  }

  /**
   * 批量索引文档
   */
  async bulkIndexDocuments(documents: IndexDocument[]): Promise<void> {
    const bulkOperations = documents.flatMap(doc => [
      { index: { _index: this.INDEX_PREFIX + this.INDICES[doc.type], _id: doc.id } },
      { ...doc, timestamp: new Date() },
    ]);

    try {
      const response = await this.elasticsearchClient.bulk({
        body: bulkOperations,
        refresh: true,
      });

      if (response.errors) {
        const erroredDocuments = [];
        response.items.forEach((action, i) => {
          const operation = Object.keys(action)[0];
          if (action[operation].error) {
            erroredDocuments.push({
              status: action[operation].status,
              error: action[operation].error,
              operation: bulkOperations[i * 2 + 1],
            });
          }
        });
        
        this.logger.error('Bulk indexing had errors', erroredDocuments);
      }
    } catch (error) {
      this.logger.error('Failed to bulk index documents', error);
      
      // 逐个重试
      for (const doc of documents) {
        await this.indexDocument(doc);
      }
    }
  }

  /**
   * 搜索
   */
  async search(
    tenantId: string,
    userId: string,
    query: SearchQuery
  ): Promise<SearchResult> {
    const startTime = Date.now();
    const queryId = this.generateQueryId();

    try {
      // 1. 构建Elasticsearch查询
      const esQuery = await this.buildElasticsearchQuery(tenantId, userId, query);
      
      // 2. 执行搜索
      const response = await this.elasticsearchClient.search({
        index: this.buildIndexPattern(query),
        body: esQuery,
      });

      // 3. 处理结果
      const items = response.hits.hits.map(hit => ({
        id: hit._id,
        type: hit._index.replace(this.INDEX_PREFIX, ''),
        score: hit._score,
        highlight: hit.highlight,
        source: hit._source,
      }));

      const result: SearchResult = {
        items,
        total: response.hits.total.value,
        aggregations: response.aggregations,
        pagination: {
          page: query.pagination.page,
          size: query.pagination.size,
          totalPages: Math.ceil(response.hits.total.value / query.pagination.size),
        },
        queryId,
        executionTime: Date.now() - startTime,
      };

      // 4. 缓存结果
      await this.cacheSearchResult(queryId, result);

      return result;
    } catch (error) {
      this.logger.error('Search failed', error);
      
      // 尝试从缓存恢复
      const cached = await this.getCachedSearchResult(tenantId, query);
      if (cached) {
        this.logger.warn('Returning cached search result due to search failure');
        return cached;
      }
      
      throw error;
    }
  }

  /**
   * 构建Elasticsearch查询
   */
  private async buildElasticsearchQuery(
    tenantId: string,
    userId: string,
    query: SearchQuery
  ): Promise<any> {
    const must: any[] = [];
    const filter: any[] = [];

    // 租户过滤
    filter.push({ term: { tenantId } });

    // 权限过滤（关键！）
    await this.applyPermissionFilters(tenantId, userId, filter);

    // 全文搜索
    if (query.query) {
      const searchType = query.options.searchType || 'match';
      
      switch (searchType) {
        case 'phrase':
          must.push({
            multi_match: {
              query: query.query,
              fields: ['title^2', 'content'],
              type: 'phrase',
            },
          });
          break;
        
        case 'prefix':
          must.push({
            multi_match: {
              query: query.query,
              fields: ['title^2', 'content'],
              type: 'phrase_prefix',
            },
          });
          break;
        
        case 'fuzzy':
          must.push({
            multi_match: {
              query: query.query,
              fields: ['title^2', 'content'],
              fuzziness: 'AUTO',
            },
          });
          break;
        
        default: // match
          must.push({
            multi_match: {
              query: query.query,
              fields: ['title^2', 'content'],
              operator: 'and',
            },
          });
      }
    }

    // 应用额外过滤条件
    for (const f of query.filters) {
      filter.push(this.buildFilterQuery(f));
    }

    // 构建完整查询
    const esQuery: any = {
      query: {
        bool: {
          must,
          filter,
        },
      },
      from: (query.pagination.page - 1) * query.pagination.size,
      size: query.pagination.size,
    };

    // 排序
    if (query.sort.length > 0) {
      esQuery.sort = query.sort.map(s => ({
        [s.field]: { order: s.direction },
      }));
    }

    // 高亮
    if (query.options.highlight) {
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

    // 聚合
    if (query.options.aggregations && query.options.aggregations.length > 0) {
      esQuery.aggs = {};
      for (const agg of query.options.aggregations) {
        esQuery.aggs[agg] = {
          terms: { field: agg, size: 10 },
        };
      }
    }

    return esQuery;
  }

  /**
   * 应用权限过滤
   * 这是搜索服务最关键的安全功能
   */
  private async applyPermissionFilters(
    tenantId: string,
    userId: string,
    filter: any[]
  ): Promise<void> {
    // 从权限服务获取用户可见的资源
    // 这里简化处理，实际应该调用PermissionService
    
    // 1. 用户自己的文档
    filter.push({ term: { 'metadata.authorId': userId } });
    
    // 2. 有明确权限的文档
    filter.push({
      terms: { 'metadata.permissions': [`user:${userId}`, 'role:*'] },
    });
    
    // 使用OR组合这两个条件
    const permissionFilter = {
      bool: {
        should: [
          { term: { 'metadata.authorId': userId } },
          { terms: { 'metadata.permissions': [`user:${userId}`, 'public'] } },
        ],
      },
    };
    
    // 替换原有的单个term查询
    const tenantIndex = filter.findIndex(f => f.term?.tenantId === tenantId);
    if (tenantIndex >= 0) {
      filter.splice(tenantIndex, 1);
    }
    
    filter.push({ term: { tenantId } });
    filter.push(permissionFilter);
  }

  /**
   * 构建过滤查询
   */
  private buildFilterQuery(filter: SearchFilter): any {
    switch (filter.operator) {
      case 'eq':
        return { term: { [filter.field]: filter.value } };
      
      case 'ne':
        return { bool: { must_not: { term: { [filter.field]: filter.value } } } };
      
      case 'gt':
        return { range: { [filter.field]: { gt: filter.value } } };
      
      case 'gte':
        return { range: { [filter.field]: { gte: filter.value } } };
      
      case 'lt':
        return { range: { [filter.field]: { lt: filter.value } } };
      
      case 'lte':
        return { range: { [filter.field]: { lte: filter.value } } };
      
      case 'in':
        return { terms: { [filter.field]: filter.value } };
      
      case 'contains':
        return { wildcard: { [filter.field]: `*${filter.value}*` } };
      
      case 'range':
        return { range: { [filter.field]: filter.value } };
      
      default:
        return { term: { [filter.field]: filter.value } };
    }
  }

  /**
   * 构建索引模式
   */
  private buildIndexPattern(query: SearchQuery): string {
    // 可以根据查询类型选择特定的索引
    return `${this.INDEX_PREFIX}*`;
  }

  /**
   * 删除文档
   */
  async deleteDocument(type: string, id: string): Promise<void> {
    const indexName = this.INDEX_PREFIX + this.INDICES[type];
    
    try {
      await this.elasticsearchClient.delete({
        index: indexName,
        id,
      });
      
      // 清除缓存
      await this.clearSearchCache(id);
      
      this.logger.debug(`Deleted document ${id} from index ${indexName}`);
    } catch (error) {
      if (error.meta?.statusCode === 404) {
        this.logger.debug(`Document ${id} not found in index ${indexName}`);
      } else {
        this.logger.error(`Failed to delete document ${id}`, error);
      }
    }
  }

  /**
   * 更新搜索缓存
   */
  private async updateSearchCache(document: IndexDocument): Promise<void> {
    const key = `search:doc:${document.id}`;
    await this.redis.setex(key, 3600, JSON.stringify(document));
  }

  /**
   * 清除搜索缓存
   */
  private async clearSearchCache(documentId: string): Promise<void> {
    const key = `search:doc:${documentId}`;
    await this.redis.del(key);
  }

  /**
   * 缓存搜索结果
   */
  private async cacheSearchResult(queryId: string, result: SearchResult): Promise<void> {
    const key = `search:result:${queryId}`;
    await this.redis.setex(key, 300, JSON.stringify(result)); // 5分钟缓存
  }

  /**
   * 获取缓存的搜索结果
   */
  private async getCachedSearchResult(
    tenantId: string,
    query: SearchQuery
  ): Promise<SearchResult | null> {
    // 生成查询签名
    const signature = this.generateQuerySignature(query);
    const key = `search:cache:${tenantId}:${signature}`;
    
    const cached = await this.redis.get(key);
    return cached ? JSON.parse(cached) : null;
  }

  /**
   * 记录索引失败
   */
  private async recordIndexFailure(document: IndexDocument, error: any): Promise<void> {
    const key = `search:failure:${document.id}`;
    const failure = {
      document,
      error: error.message,
      timestamp: new Date(),
    };
    
    await this.redis.setex(key, 86400, JSON.stringify(failure)); // 24小时过期
    
    // 同时推送到重试队列
    await this.redis.rpush('search:retry:queue', JSON.stringify(failure));
  }

  /**
   * 重试失败的索引
   */
  @Interval(60000) // 每分钟
  async retryFailedIndexes(): Promise<void> {
    const failures = await this.redis.lrange('search:retry:queue', 0, 99);
    
    if (failures.length > 0) {
      this.logger.log(`Retrying ${failures.length} failed index operations`);
      
      for (const failure of failures) {
        try {
          const parsed = JSON.parse(failure);
          await this.indexDocument(parsed.document);
          
          // 成功后从队列移除
          await this.redis.lrem('search:retry:queue', 1, failure);
        } catch (error) {
          this.logger.error('Failed to retry index', error);
        }
      }
    }
  }

  /**
   * 同步索引一致性
   */
  async syncIndexConsistency(): Promise<void> {
    // 检查主数据库和搜索索引的一致性
    // 修复不一致的数据
    this.logger.log('Syncing index consistency');
  }

  /**
   * 生成查询ID
   */
  private generateQueryId(): string {
    return `query_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * 生成查询签名
   */
  private generateQuerySignature(query: SearchQuery): string {
    // 简化的签名生成
    return Buffer.from(JSON.stringify(query)).toString('base64');
  }

  /**
   * 获取索引统计
   */
  async getIndexStats(): Promise<Record<string, any>> {
    const stats = await this.elasticsearchClient.indices.stats({
      index: `${this.INDEX_PREFIX}*`,
    });
    
    return {
      totalDocuments: stats._all.total.docs.count,
      totalSize: stats._all.total.store.size_in_bytes,
      indices: Object.keys(stats.indices).map(index => ({
        name: index,
        documentCount: stats.indices[index].total.docs.count,
        size: stats.indices[index].total.store.size_in_bytes,
      })),
    };
  }

  /**
   * 健康检查
   */
  async healthCheck(): Promise<{ status: string; details: any }> {
    try {
      const health = await this.elasticsearchClient.cluster.health();
      return {
        status: 'healthy',
        details: health,
      };
    } catch (error) {
      return {
        status: 'unhealthy',
        details: { error: error.message },
      };
    }
  }
}