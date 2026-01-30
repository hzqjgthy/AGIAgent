import React from 'react';
import { MessageSquare, FileText, Network, TrendingUp, Users, Clock } from 'lucide-react';

const DashboardPage: React.FC = () => {
  // 模拟数据
  const stats = [
    {
      name: '总对话数',
      value: '1,234',
      change: '+12.5%',
      icon: MessageSquare,
      color: 'blue',
    },
    {
      name: '知识文档',
      value: '567',
      change: '+8.3%',
      icon: FileText,
      color: 'green',
    },
    {
      name: '知识节点',
      value: '8,901',
      change: '+23.1%',
      icon: Network,
      color: 'purple',
    },
    {
      name: '活跃用户',
      value: '345',
      change: '+5.7%',
      icon: Users,
      color: 'orange',
    },
  ];

  const recentActivities = [
    {
      id: 1,
      user: '张三',
      action: '上传了新文档',
      target: '产品手册.pdf',
      time: '2分钟前',
      type: 'upload',
    },
    {
      id: 2,
      user: '李四',
      action: '创建了新对话',
      target: '如何使用API',
      time: '15分钟前',
      type: 'chat',
    },
    {
      id: 3,
      user: '系统',
      action: '处理完成',
      target: '知识图谱更新',
      time: '1小时前',
      type: 'system',
    },
    {
      id: 4,
      user: '王五',
      action: '搜索知识库',
      target: '支付流程',
      time: '2小时前',
      type: 'search',
    },
  ];

  const topQueries = [
    { query: '如何注册账号', count: 234 },
    { query: '产品功能介绍', count: 189 },
    { query: '价格方案', count: 156 },
    { query: '技术支持', count: 134 },
    { query: '使用教程', count: 98 },
  ];

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-7xl mx-auto">
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-800">数据看板</h1>
          <p className="text-gray-600 mt-2">智能客服系统运行状态和数据统计</p>
        </div>

        {/* 统计卡片 */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          {stats.map((stat) => {
            const Icon = stat.icon;
            return (
              <div key={stat.name} className="bg-white rounded-lg shadow-sm p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-gray-600">{stat.name}</p>
                    <p className="text-2xl font-bold text-gray-900 mt-2">{stat.value}</p>
                    <p className={`text-sm mt-2 ${stat.change.startsWith('+') ? 'text-green-600' : 'text-red-600'}`}>
                      {stat.change}
                      <span className="text-gray-500 ml-1">较上月</span>
                    </p>
                  </div>
                  <div className={`p-3 bg-${stat.color}-100 rounded-lg`}>
                    <Icon size={24} className={`text-${stat.color}-600`} />
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* 最近活动 */}
          <div className="bg-white rounded-lg shadow-sm p-6">
            <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
              <Clock size={24} />
              最近活动
            </h2>
            <div className="space-y-4">
              {recentActivities.map((activity) => (
                <div key={activity.id} className="flex items-start gap-3 p-3 hover:bg-gray-50 rounded-lg transition-colors">
                  <div className="flex-shrink-0 w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center">
                    {activity.type === 'upload' && <FileText size={20} className="text-blue-600" />}
                    {activity.type === 'chat' && <MessageSquare size={20} className="text-blue-600" />}
                    {activity.type === 'system' && <Network size={20} className="text-blue-600" />}
                    {activity.type === 'search' && <TrendingUp size={20} className="text-blue-600" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-gray-800">
                      <span className="font-medium">{activity.user}</span>
                      <span className="text-gray-600">{activity.action}</span>
                      <span className="font-medium text-blue-600">{activity.target}</span>
                    </p>
                    <p className="text-xs text-gray-500 mt-1">{activity.time}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* 热门查询 */}
          <div className="bg-white rounded-lg shadow-sm p-6">
            <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
              <TrendingUp size={24} />
              热门查询
            </h2>
            <div className="space-y-3">
              {topQueries.map((item, index) => (
                <div key={item.query} className="flex items-center gap-3">
                  <div className="flex-shrink-0 w-8 h-8 bg-gray-100 rounded-full flex items-center justify-center font-medium text-gray-600">
                    {index + 1}
                  </div>
                  <div className="flex-1">
                    <div className="flex justify-between items-center">
                      <span className="text-gray-800">{item.query}</span>
                      <span className="text-sm text-gray-500">{item.count}次</span>
                    </div>
                    <div className="mt-1 w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-blue-600 h-2 rounded-full"
                        style={{ width: `${(item.count / topQueries[0].count) * 100}%` }}
                      />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* 系统状态 */}
        <div className="mt-6 bg-white rounded-lg shadow-sm p-6">
          <h2 className="text-xl font-semibold mb-4">系统状态</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <h3 className="text-sm font-medium text-gray-600 mb-3">RAG服务</h3>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">状态</span>
                  <span className="text-green-600 font-medium">运行中</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">向量数量</span>
                  <span className="font-medium">12,345</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">平均响应时间</span>
                  <span className="font-medium">245ms</span>
                </div>
              </div>
            </div>
            <div>
              <h3 className="text-sm font-medium text-gray-600 mb-3">GraphRAG服务</h3>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">状态</span>
                  <span className="text-green-600 font-medium">运行中</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">节点数</span>
                  <span className="font-medium">8,901</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">关系数</span>
                  <span className="font-medium">23,456</span>
                </div>
              </div>
            </div>
            <div>
              <h3 className="text-sm font-medium text-gray-600 mb-3">数据库</h3>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">状态</span>
                  <span className="text-green-600 font-medium">运行中</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">连接数</span>
                  <span className="font-medium">45/100</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-600">存储使用</span>
                  <span className="font-medium">2.3 GB</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;