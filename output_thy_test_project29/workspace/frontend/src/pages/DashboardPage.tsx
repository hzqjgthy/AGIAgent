import React, { useState, useEffect } from 'react';
import { BarChart3, MessageSquare, FileText, TrendingUp, Clock, CheckCircle } from 'lucide-react';
import { chatService } from '../services/chatService';

export const DashboardPage: React.FC = () => {
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadAnalytics();
  }, []);

  const loadAnalytics = async () => {
    try {
      const data = await chatService.getAnalytics();
      setAnalytics(data);
    } catch (error) {
      console.error('加载分析数据失败:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-500">加载中...</div>
      </div>
    );
  }

  const stats = [
    {
      name: '总查询数',
      value: analytics?.total_queries || 0,
      icon: MessageSquare,
      color: 'from-blue-500 to-cyan-500',
    },
    {
      name: '成功率',
      value: `${((analytics?.success_rate || 0) * 100).toFixed(1)}%`,
      icon: CheckCircle,
      color: 'from-emerald-500 to-green-500',
    },
    {
      name: '平均响应时间',
      value: `${(analytics?.avg_response_time || 0).toFixed(2)}s`,
      icon: Clock,
      color: 'from-purple-500 to-pink-500',
    },
    {
      name: 'RAG使用率',
      value: `${((analytics?.rag_usage_rate || 0) * 100).toFixed(1)}%`,
      icon: BarChart3,
      color: 'from-orange-500 to-red-500',
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">数据看板</h1>
        <p className="text-gray-600 mt-2">系统性能和使用统计</p>
      </div>

      {/* 统计卡片 */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.name}
              className="bg-white rounded-2xl shadow-lg p-6 hover:shadow-xl transition-shadow"
            >
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-gray-600 text-sm font-medium">{stat.name}</p>
                  <p className="text-3xl font-bold text-gray-900 mt-2">{stat.value}</p>
                </div>
                <div className={`w-14 h-14 rounded-xl bg-gradient-to-r ${stat.color} flex items-center justify-center text-white shadow-lg`}>
                  <Icon className="w-7 h-7" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* 性能指标 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl shadow-lg p-6">
          <h3 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-indigo-500" />
            系统性能
          </h3>
          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-sm mb-2">
                <span className="text-gray-600">成功率</span>
                <span className="font-semibold text-gray-900">
                  {((analytics?.success_rate || 0) * 100).toFixed(1)}%
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-3">
                <div
                  className="bg-gradient-to-r from-emerald-400 to-green-500 h-3 rounded-full transition-all"
                  style={{ width: `${(analytics?.success_rate || 0) * 100}%` }}
                />
              </div>
            </div>
            <div>
              <div className="flex justify-between text-sm mb-2">
                <span className="text-gray-600">RAG使用率</span>
                <span className="font-semibold text-gray-900">
                  {((analytics?.rag_usage_rate || 0) * 100).toFixed(1)}%
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-3">
                <div
                  className="bg-gradient-to-r from-blue-400 to-indigo-500 h-3 rounded-full transition-all"
                  style={{ width: `${(analytics?.rag_usage_rate || 0) * 100}%` }}
                />
              </div>
            </div>
            <div>
              <div className="flex justify-between text-sm mb-2">
                <span className="text-gray-600">GraphRAG使用率</span>
                <span className="font-semibold text-gray-900">
                  {((analytics?.graph_usage_rate || 0) * 100).toFixed(1)}%
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-3">
                <div
                  className="bg-gradient-to-r from-purple-400 to-pink-500 h-3 rounded-full transition-all"
                  style={{ width: `${(analytics?.graph_usage_rate || 0) * 100}%` }}
                />
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-2xl shadow-lg p-6">
          <h3 className="text-lg font-bold text-gray-900 mb-4 flex items-center gap-2">
            <FileText className="w-5 h-5 text-purple-500" />
            技术栈信息
          </h3>
          <div className="space-y-3">
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-700">RAG引擎</span>
              <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-medium">
                已启用
              </span>
            </div>
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-700">GraphRAG</span>
              <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-medium">
                已启用
              </span>
            </div>
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-700">向量数据库</span>
              <span className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-medium">
                ChromaDB
              </span>
            </div>
            <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
              <span className="text-gray-700">图数据库</span>
              <span className="px-3 py-1 bg-blue-100 text-blue-700 rounded-full text-sm font-medium">
                Neo4j
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};