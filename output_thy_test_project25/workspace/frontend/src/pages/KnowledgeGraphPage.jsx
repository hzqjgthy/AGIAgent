import { useState, useEffect } from 'react'
import { graphService } from '../services/api'
import './KnowledgeGraphPage.css'

function KnowledgeGraphPage() {
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] })
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState([])
  
  useEffect(() => {
    fetchGraphData()
    fetchGraphStats()
  }, [])
  
  const fetchGraphData = async () => {
    try {
      setLoading(true)
      const response = await graphService.getGraphData(50)
      setGraphData(response)
    } catch (error) {
      console.error('获取图谱数据失败:', error)
    } finally {
      setLoading(false)
    }
  }
  
  const fetchGraphStats = async () => {
    try {
      const response = await graphService.getGraphStats()
      setStats(response)
    } catch (error) {
      console.error('获取图谱统计失败:', error)
    }
  }
  
  const handleSearch = async () => {
    if (!searchQuery.trim()) return
    
    try {
      const response = await graphService.searchGraph(searchQuery)
      setSearchResults(response.results)
    } catch (error) {
      console.error('搜索失败:', error)
    }
  }
  
  return (
    <div className="graph-page">
      <div className="page-header">
        <h2>🕸️ 知识图谱</h2>
        <p>可视化展示实体关系和知识结构</p>
      </div>
      
      {stats && (
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon">📊</div>
            <div className="stat-info">
              <div className="stat-value">{stats.node_count}</div>
              <div className="stat-label">实体数量</div>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">🔗</div>
            <div className="stat-info">
              <div className="stat-value">{stats.edge_count}</div>
              <div className="stat-label">关系数量</div>
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-icon">📦</div>
            <div className="stat-info">
              <div className="stat-value">{stats.type_distribution.length}</div>
              <div className="stat-label">实体类型</div>
            </div>
          </div>
        </div>
      )}
      
      <div className="search-section">
        <div className="search-box">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
            placeholder="搜索实体..."
            className="search-input"
          />
          <button className="btn-search" onClick={handleSearch}>
            搜索
          </button>
        </div>
        
        {searchResults.length > 0 && (
          <div className="search-results">
            <h4>搜索结果 ({searchResults.length})</h4>
            {searchResults.map((result, idx) => (
              <div key={idx} className="result-item">
                <span className="result-name">{result.name}</span>
                <span className="result-type">{result.type}</span>
              </div>
            ))}
          </div>
        )}
      </div>
      
      <div className="graph-visualization">
        <h3>图谱可视化</h3>
        {loading ? (
          <div className="loading">加载中...</div>
        ) : graphData.nodes.length === 0 ? (
          <div className="empty-state">
            <p>暂无图谱数据，请先上传文档</p>
          </div>
        ) : (
          <div className="graph-container">
            <svg className="graph-svg">
              {graphData.nodes.map((node, idx) => {
                const x = (idx * 50 + 50) % 800
                const y = (idx * 30 + 50) % 500
                return (
                  <g key={node.id} className="node-group">
                    <circle
                      cx={x}
                      cy={y}
                      r="25"
                      fill="#667eea"
                      stroke="#764ba2"
                      strokeWidth="2"
                    />
                    <text
                      x={x}
                      y={y + 5}
                      textAnchor="middle"
                      fill="white"
                      fontSize="12"
                      fontWeight="bold"
                    >
                      {node.label.substring(0, 4)}
                    </text>
                    <text
                      x={x}
                      y={y + 40}
                      textAnchor="middle"
                      fill="#1e293b"
                      fontSize="11"
                    >
                      {node.label}
                    </text>
                  </g>
                )
              })}
              {graphData.edges.map((edge, idx) => {
                const sourceNode = graphData.nodes.find(n => n.id === edge.source)
                const targetNode = graphData.nodes.find(n => n.id === edge.target)
                if (!sourceNode || !targetNode) return null
                
                const sourceIdx = graphData.nodes.indexOf(sourceNode)
                const targetIdx = graphData.nodes.indexOf(targetNode)
                
                const x1 = (sourceIdx * 50 + 50) % 800
                const y1 = (sourceIdx * 30 + 50) % 500
                const x2 = (targetIdx * 50 + 50) % 800
                const y2 = (targetIdx * 30 + 50) % 500
                
                return (
                  <g key={idx} className="edge-group">
                    <line
                      x1={x1}
                      y1={y1}
                      x2={x2}
                      y2={y2}
                      stroke="#94a3b8"
                      strokeWidth="2"
                      markerEnd="url(#arrow)"
                    />
                  </g>
                )
              })}
              <defs>
                <marker
                  id="arrow"
                  markerWidth="10"
                  markerHeight="10"
                  refX="30"
                  refY="3"
                  orient="auto"
                  markerUnits="strokeWidth"
                >
                  <path d="M0,0 L0,6 L9,3 z" fill="#94a3b8" />
                </marker>
              </defs>
            </svg>
          </div>
        )}
      </div>
      
      {stats && stats.type_distribution.length > 0 && (
        <div className="type-distribution">
          <h3>实体类型分布</h3>
          <div className="type-list">
            {stats.type_distribution.map((type, idx) => (
              <div key={idx} className="type-item">
                <span className="type-name">{type.type}</span>
                <span className="type-count">{type.count}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>  )
}

export default KnowledgeGraphPage