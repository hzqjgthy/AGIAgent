import React, { useState, useEffect, useRef } from 'react';
import { Search, Network, Loader2, RefreshCw } from 'lucide-react';
import { useGetGraphStats, useSearchGraph, useGetSubgraph } from '../services/knowledgeService';

const GraphPage: React.FC = () => {
  const [searchEntity, setSearchEntity] = useState('');
  const containerRef = useRef<HTMLDivElement>(null);
  
  const { data: stats, isLoading: statsLoading, refetch } = useGetGraphStats();
  const searchGraph = useSearchGraph();
  const getSubgraph = useGetSubgraph();
  const [graphData, setGraphData] = useState<any>(null);

  useEffect(() => {
    // 在实际项目中，这里应该使用vis-network或react-force-graph来渲染图谱
    // 这里简化处理，只显示数据
  }, [graphData]);

  const handleSearch = async () => {
    if (!searchEntity.trim()) return;
    
    try {
      const result = await getSubgraph.mutateAsync({ entity: searchEntity, radius: 2 });
      setGraphData(result);
    } catch (error) {
      console.error('搜索失败:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-7xl mx-auto">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-800">知识图谱可视化</h1>
          <p className="text-gray-600 mt-2">探索实体关系和知识网络</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* 左侧：统计和搜索 */}
          <div className="space-y-6">
            {/* 统计信息 */}
            <div className="bg-white rounded-lg shadow-sm p-6">
              <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                <Network size={24} />
                图谱统计
              </h2>
              {statsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 size={32} className="animate-spin text-blue-600" />
                </div>
              ) : stats ? (
                <div className="space-y-4">
                  <div className="flex justify-between items-center p-3 bg-blue-50 rounded-lg">
                    <span className="text-gray-600">总节点数</span>
                    <span className="text-2xl font-bold text-blue-600">{stats.total_nodes}</span>
                  </div>
                  <div className="flex justify-between items-center p-3 bg-green-50 rounded-lg">
                    <span className="text-gray-600">总关系数</span>
                    <span className="text-2xl font-bold text-green-600">{stats.total_edges}</span>
                  </div>
                  <div className="border-t pt-3">
                    <h3 className="font-medium text-gray-700 mb-2">节点类型分布</h3>
                    <div className="space-y-2">
                      {Object.entries(stats.node_types).map(([type, count]) => (
                        <div key={type} className="flex justify-between text-sm">
                          <span className="text-gray-600">{type}</span>
                          <span className="font-medium">{count as number}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="border-t pt-3">
                    <h3 className="font-medium text-gray-700 mb-2">关系类型分布</h3>
                    <div className="space-y-2">
                      {Object.entries(stats.relation_types).slice(0, 5).map(([type, count]) => (
                        <div key={type} className="flex justify-between text-sm">
                          <span className="text-gray-600">{type}</span>
                          <span className="font-medium">{count as number}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="text-center py-8 text-gray-400">
                  暂无统计数据
                </div>
              )}
              <button
                onClick={() => refetch()}
                className="mt-4 w-full py-2 border border-gray-300 rounded-lg hover:bg-gray-50 flex items-center justify-center gap-2"
              >
                <RefreshCw size={16} />
                刷新统计
              </button>
            </div>

            {/* 搜索框 */}
            <div className="bg-white rounded-lg shadow-sm p-6">
              <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                <Search size={24} />
                实体搜索
              </h2>
              <div className="space-y-3">
                <input
                  type="text"
                  value={searchEntity}
                  onChange={(e) => setSearchEntity(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
                  placeholder="输入实体名称..."
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <button
                  onClick={handleSearch}
                  disabled={getSubgraph.isPending}
                  className="w-full py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300"
                >
                  {getSubgraph.isPending ? '搜索中...' : '搜索实体'}
                </button>
              </div>
            </div>
          </div>

          {/* 右侧：图谱可视化 */}
          <div className="lg:col-span-2">
            <div className="bg-white rounded-lg shadow-sm p-6 h-full">
              <h2 className="text-xl font-semibold mb-4">图谱可视化</h2>
              
              <div 
                ref={containerRef}
                className="bg-gray-50 rounded-lg border border-gray-200 h-[600px] flex items-center justify-center"
              >
                {graphData && graphData.nodes.length > 0 ? (
                  <div className="text-center">
                    <div className="mb-4">
                      <Network size={64} className="mx-auto text-blue-600" />
                    </div>
                    <h3 className="text-lg font-semibold mb-2">找到 {graphData.nodes.length} 个相关节点</h3>
                    <p className="text-gray-600 mb-4">
                      {graphData.edges.length} 条关系
                    </p>
                    <div className="grid grid-cols-3 gap-4 max-w-md mx-auto text-left">
                      {graphData.nodes.slice(0, 6).map((node: any) => (
                        <div key={node.id} className="p-3 bg-white border rounded-lg">
                          <div className="font-medium text-sm truncate">{node.name}</div>
                          <div className="text-xs text-gray-500">{node.type}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="text-center text-gray-400">
                    <Network size={64} className="mx-auto mb-4" />
                    <p>请搜索实体以查看知识图谱</p>
                  </div>
                )}
              </div>

              {/* 图谱说明 */}
              <div className="mt-4 p-4 bg-blue-50 rounded-lg">
                <h3 className="font-medium text-blue-800 mb-2">使用说明</h3>
                <ul className="text-sm text-blue-700 space-y-1">
                  <li>• 输入实体名称搜索相关知识</li>
                  <li>• 图谱显示实体之间的关系网络</li>
                  <li>• 可以查看实体的属性和关系类型</li>
                  <li>• 支持多跳关系探索</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default GraphPage;