import api from './api'
import type { 
  GraphEntity, 
  GraphStats, 
  GraphVisualizationData,
  ExtractEntitiesRequest,
  ExtractEntitiesResponse 
} from '@/types'

export const knowledgeService = {
  // 获取知识图谱统计信息
  getStats: async (): Promise<GraphStats> => {
    return api.get('/knowledge/stats')
  },

  // 搜索实体
  searchEntities: async (params?: { keyword?: string; type?: string; limit?: number }) => {
    return api.get('/knowledge/entities', { params })
  },

  // 获取子图数据（用于可视化）
  getSubgraph: async (centerEntityName: string, depth: number = 2): Promise<GraphVisualizationData> => {
    return api.get('/knowledge/graph/subgraph', { 
      params: { center_entity_name: centerEntityName, max_depth: depth } 
    })
  },

  // 创建实体
  createEntity: async (data: { name: string; type: string; properties?: Record<string, any> }) => {
    return api.post('/knowledge/entities', data)
  },

  // 删除实体
  deleteEntity: async (entityId: string) => {
    return api.delete(`/knowledge/entities/${entityId}`)
  },

  // 从文本中提取实体和关系
  extractEntities: async (data: ExtractEntitiesRequest): Promise<ExtractEntitiesResponse> => {
    return api.post('/knowledge/extract', data)
  }
}