import React, { useState, useEffect, useRef } from 'react';
import { 
  Layout, Card, Input, Button, Space, Tag, Statistic, Row, Col, 
  Spin, Empty, Tooltip, Drawer, Descriptions, message 
} from 'antd';
import { 
  SearchOutlined, ThunderboltOutlined, NodeIndexOutlined, 
  ApiOutlined, ExpandOutlined, InfoCircleOutlined 
} from '@ant-design/icons';
import { graphAPI } from '../services/api';
import './GraphVisualization.css';

const { Search } = Input;
const { Content } = Layout;

const GraphVisualization = () => {
  const svgRef = useRef(null);
  const [loading, setLoading] = useState(false);
  const [searching, setSearching] = useState(false);
  const [graphData, setGraphData] = useState({ nodes: [], links: [] });
  const [statistics, setStatistics] = useState(null);
  const [selectedNode, setSelectedNode] = useState(null);
  const [detailVisible, setDetailVisible] = useState(false);
  const [nodeDetails, setNodeDetails] = useState(null);
  
  // 图谱配置
  const [config, setConfig] = useState({
    nodeRadius: 25,
    linkDistance: 150,
    repulsion: 500,
  });
  
  // 初始化
  useEffect(() => {
    loadStatistics();
  }, []);
  
  // 加载图谱统计
  const loadStatistics = async () => {
    try {
      const response = await graphAPI.getStatistics();
      setStatistics(response);
    } catch (error) {
      console.error('加载统计失败:', error);
    }
  };
  
  // 搜索图谱
  const handleSearch = async (value) => {
    if (!value || !value.trim()) {
      message.warning('请输入搜索关键词');
      return;
    }
    
    setSearching(true);
    try {
      const response = await graphAPI.searchGraph({
        query: value.trim(),
        max_depth: 2,
      });
      
      if (response.nodes && response.nodes.length > 0) {
        // 转换数据格式为可视化格式
        const nodes = response.nodes.map(node => ({
          id: node.id,
          name: node.name,
          type: node.type,
          description: node.description,
        }));
        
        const links = (response.relationships || []).map(rel => ({
          source: rel.source,
          target: rel.target,
          type: rel.type,
          description: rel.description,
        }));
        
        setGraphData({ nodes, links });
        drawGraph(nodes, links);
      } else {
        message.info('未找到相关实体');
        setGraphData({ nodes: [], links: [] });
      }
    } catch (error) {
      console.error('搜索失败:', error);
      message.error('搜索失败');
    } finally {
      setSearching(false);
    }
  };
  
  // 绘制图谱
  const drawGraph = (nodes, links) => {
    const svg = svgRef.current;
    if (!svg) return;
    
    // 清空画布
    while (svg.firstChild) {
      svg.removeChild(svg.firstChild);
    }
    
    if (nodes.length === 0) {
      return;
    }
    
    const width = svg.clientWidth || 800;
    const height = svg.clientHeight || 600;
    
    // 创建箭头标记
    const defs = document.createElementNS('http://www.w3.org/2000/svg', 'defs');
    const marker = document.createElementNS('http://www.w3.org/2000/svg', 'marker');
    marker.setAttribute('id', 'arrowhead');
    marker.setAttribute('viewBox', '0 0 10 10');
    marker.setAttribute('refX', '30');
    marker.setAttribute('refY', '5');
    marker.setAttribute('markerWidth', '6');
    marker.setAttribute('markerHeight', '6');
    marker.setAttribute('orient', 'auto');
    
    const polygon = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
    polygon.setAttribute('points', '0 0, 10 5, 0 10');
    polygon.setAttribute('fill', '#999');
    marker.appendChild(polygon);
    defs.appendChild(marker);
    svg.appendChild(defs);
    
    // 简单的力导向布局模拟
    const centerX = width / 2;
    const centerY = height / 2;
    const radius = Math.min(width, height) / 3;
    
    // 计算节点位置（圆形布局）
    const nodePositions = {};
    nodes.forEach((node, i) => {
      const angle = (2 * Math.PI * i) / nodes.length;
      nodePositions[node.id] = {
        x: centerX + radius * Math.cos(angle),
        y: centerY + radius * Math.sin(angle),
      };
    });
    
    // 绘制连接线
    links.forEach(link => {
      const source = nodePositions[link.source];
      const target = nodePositions[link.target];
      
      if (source && target) {
        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        line.setAttribute('x1', source.x);
        line.setAttribute('y1', source.y);
        line.setAttribute('x2', target.x);
        line.setAttribute('y2', target.y);
        line.setAttribute('stroke', '#999');
        line.setAttribute('stroke-width', '2');
        line.setAttribute('marker-end', 'url(#arrowhead)');
        line.setAttribute('class', 'graph-link');
        
        // 添加关系类型标签
        const midX = (source.x + target.x) / 2;
        const midY = (source.y + target.y) / 2;
        
        const textBg = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        textBg.setAttribute('x', midX - 30);
        textBg.setAttribute('y', midY - 10);
        textBg.setAttribute('width', '60');
        textBg.setAttribute('height', '20');
        textBg.setAttribute('fill', 'white');
        textBg.setAttribute('rx', '4');
        svg.appendChild(textBg);
        
        const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
        text.setAttribute('x', midX);
        text.setAttribute('y', midY + 5);
        text.setAttribute('text-anchor', 'middle');
        text.setAttribute('class', 'link-label');
        text.setAttribute('fill', '#666');
        text.setAttribute('font-size', '11');
        text.textContent = link.type;
        svg.appendChild(text);
        
        svg.appendChild(line);
      }
    });
    
    // 绘制节点
    const typeColors = {
      'PERSON': '#667eea',
      'ORGANIZATION': '#f59e0b',
      'PRODUCT': '#10b981',
      'LOCATION': '#ef4444',
      'CONCEPT': '#8b5cf6',
      'EVENT': '#ec4899',
    };
    
    nodes.forEach(node => {
      const pos = nodePositions[node.id];
      const color = typeColors[node.type] || '#6b7280';
      
      // 节点组
      const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
      g.setAttribute('class', 'graph-node');
      g.style.cursor = 'pointer';
      
      // 节点圆形
      const circle = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
      circle.setAttribute('cx', pos.x);
      circle.setAttribute('cy', pos.y);
      circle.setAttribute('r', config.nodeRadius);
      circle.setAttribute('fill', color);
      circle.setAttribute('stroke', 'white');
      circle.setAttribute('stroke-width', '3');
      circle.setAttribute('filter', 'url(#shadow)');
      g.appendChild(circle);
      
      // 节点图标
      const icon = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      icon.setAttribute('x', pos.x);
      icon.setAttribute('y', pos.y);
      icon.setAttribute('text-anchor', 'middle');
      icon.setAttribute('dominant-baseline', 'central');
      icon.setAttribute('fill', 'white');
      icon.setAttribute('font-size', '16');
      icon.setAttribute('font-weight', 'bold');
      icon.textContent = node.name.charAt(0).toUpperCase();
      g.appendChild(icon);
      
      // 节点标签
      const label = document.createElementNS('http://www.w3.org/2000/svg', 'text');
      label.setAttribute('x', pos.x);
      label.setAttribute('y', pos.y + config.nodeRadius + 15);
      label.setAttribute('text-anchor', 'middle');
      label.setAttribute('class', 'node-label');
      label.setAttribute('fill', '#262626');
      label.setAttribute('font-size', '12');
      label.setAttribute('font-weight', '500');
      label.textContent = node.name.length > 10 ? node.name.substring(0, 10) + '...' : node.name;
      g.appendChild(label);
      
      // 点击事件
      g.addEventListener('click', () => showNodeDetails(node));
      
      svg.appendChild(g);
    });
    
    // 添加滤镜
    const filter = document.createElementNS('http://www.w3.org/2000/svg', 'filter');
    filter.setAttribute('id', 'shadow');
    filter.setAttribute('x', '-50%');
    filter.setAttribute('y', '-50%');
    filter.setAttribute('width', '200%');
    filter.setAttribute('height', '200%');
    
    const feDropShadow = document.createElementNS('http://www.w3.org/2000/svg', 'feDropShadow');
    feDropShadow.setAttribute('dx', '0');
    feDropShadow.setAttribute('dy', '2');
    feDropShadow.setAttribute('stdDeviation', '3');
    feDropShadow.setAttribute('flood-opacity', '0.3');
    filter.appendChild(feDropShadow);
    defs.appendChild(filter);
  };
  
  // 显示节点详情
  const showNodeDetails = async (node) => {
    setSelectedNode(node);
    setDetailVisible(true);
    
    try {
      const response = await graphAPI.getEntityDetails(node.name);
      setNodeDetails(response);
    } catch (error) {
      console.error('获取节点详情失败:', error);
    }
  };
  
  // 获取类型颜色
  const getTypeColor = (type) => {
    const colors = {
      'PERSON': 'blue',
      'ORGANIZATION': 'orange',
      'PRODUCT': 'green',
      'LOCATION': 'red',
      'CONCEPT': 'purple',
      'EVENT': 'pink',
    };
    return colors[type] || 'default';
  };
  
  return (
    <Layout className="graph-layout">
      <Content className="graph-content">
        {/* 统计卡片 */}
        <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
          <Col span={8}>
            <Card>
              <Statistic
                title="实体总数"
                value={statistics?.total_entities || 0}
                prefix={<NodeIndexOutlined />}
                valueStyle={{ color: '#667eea' }}
              />
            </Card>
          </Col>
          <Col span={8}>
            <Card>
              <Statistic
                title="关系总数"
                value={statistics?.total_relations || 0}
                prefix={<ApiOutlined />}
                valueStyle={{ color: '#52c41a' }}
              />
            </Card>
          </Col>
          <Col span={8}>
            <Card>
              <Statistic
                title="实体类型"
                value={statistics?.entity_types?.length || 0}
                prefix={<ThunderboltOutlined />}
                valueStyle={{ color: '#1890ff' }}
              />
            </Card>
          </Col>
        </Row>
        
        {/* 实体类型分布 */}
        {statistics?.entity_types && statistics.entity_types.length > 0 && (
          <Card 
            title="实体类型分布" 
            style={{ marginBottom: 16 }}
            className="type-distribution-card"
          >
            <Space size={[8, 16]} wrap>
              {statistics.entity_types.map((type, idx) => (
                <Tag 
                  key={idx} 
                  color={getTypeColor(type.type)}
                  className="type-tag"
                >
                  {type.type}: {type.count}
                </Tag>
              ))}
            </Space>
          </Card>
        )}
        
        {/* 搜索和可视化区域 */}
        <Card
          title={
            <Space>
              <ThunderboltOutlined />
              <span>知识图谱可视化</span>
            </Space>
          }
          extra={
            <Space>
              <Button
                icon={<ExpandOutlined />}
                onClick={() => {
                  if (graphData.nodes.length > 0) {
                    drawGraph(graphData.nodes, graphData.links);
                  }
                }}
              >
                刷新布局
              </Button>
            </Space>
          }
          className="graph-card"
        >
          {/* 搜索栏 */}
          <div className="graph-search">
            <Search
              placeholder="输入实体名称或关键词进行搜索..."
              enterButton={<Button type="primary" icon={<SearchOutlined />}>搜索</Button>}
              size="large"
              onSearch={handleSearch}
              loading={searching}
              allowClear
            />
          </div>
          
          {/* 图例 */}
          {graphData.nodes.length > 0 && (
            <div className="graph-legend">
              <Space size="middle">
                <span className="legend-title">图例：</span>
                <div className="legend-items">
                  {[
                    { type: 'PERSON', label: '人物', color: '#667eea' },
                    { type: 'ORGANIZATION', label: '组织', color: '#f59e0b' },
                    { type: 'PRODUCT', label: '产品', color: '#10b981' },
                    { type: 'LOCATION', label: '地点', color: '#ef4444' },
                    { type: 'CONCEPT', label: '概念', color: '#8b5cf6' },
                  ].map((item) => (
                    <div key={item.type} className="legend-item">
                      <span 
                        className="legend-color" 
                        style={{ backgroundColor: item.color }}
                      />
                      <span>{item.label}</span>
                    </div>
                  ))}
                </div>
              </Space>
            </div>
          )}
          
          {/* SVG画布 */}
          <div className="graph-canvas-container">
            {searching ? (
              <div className="graph-loading">
                <Spin size="large" />
                <p>正在搜索知识图谱...</p>
              </div>
            ) : graphData.nodes.length === 0 ? (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description={
                  <div>
                    <p>在上方搜索框输入关键词</p>
                    <p className="empty-hint">系统将从知识图谱中检索相关实体和关系</p>
                  </div>
                }
              />
            ) : (
              <svg
                ref={svgRef}
                className="graph-svg"
                width="100%"
                height="600"
                viewBox="0 0 800 600"
              />
            )}
          </div>
        </Card>
        
        {/* 节点详情抽屉 */}
        <Drawer
          title={
            <Space>
              <InfoCircleOutlined />
              <span>实体详情</span>
            </Space>
          }
          placement="right"
          width={400}
          onClose={() => setDetailVisible(false)}
          open={detailVisible}
        >
          {selectedNode && (
            <Descriptions column={1} bordered>
              <Descriptions.Item label="名称">
                <Tag color={getTypeColor(selectedNode.type)}>
                  {selectedNode.name}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="类型">
                <Tag color={getTypeColor(selectedNode.type)}>
                  {selectedNode.type}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="描述">
                {selectedNode.description || '-'}
              </Descriptions.Item>
              {nodeDetails && (
                <>
                  <Descriptions.Item label="关系数">
                    {nodeDetails.relation_count || 0}
                  </Descriptions.Item>
                  <Descriptions.Item label="连接的实体">
                    <div className="connected-entities">
                      {nodeDetails.connected_entities?.length > 0 ? (
                        nodeDetails.connected_entities.map((entity, idx) => (
                          <Tag key={idx} color="blue">
                            {entity}
                          </Tag>
                        ))
                      ) : (
                        '-'
                      )}
                    </div>
                  </Descriptions.Item>
                </>
              )}
            </Descriptions>
          )}
        </Drawer>
      </Content>
    </Layout>
  );
};

export default GraphVisualization;