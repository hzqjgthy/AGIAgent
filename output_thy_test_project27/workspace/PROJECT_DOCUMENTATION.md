# 智能客服系统 - 完整项目文档

## 项目概述

这是一个基于RAG（检索增强生成）和GraphRAG（图增强检索）技术的智能客服系统，提供高效的知识管理和智能问答能力。

### 核心特性

- **RAG技术**：基于向量数据库的语义检索
- **GraphRAG技术**：结合知识图谱的混合检索
- **全栈架构**：Python后端 + React前端
- **Docker部署**：容器化部署方案
- **美观界面**：现代化UI设计
- **完整测试**：单元测试和集成测试

## 技术栈

### 后端
- **框架**：FastAPI
- **向量数据库**：ChromaDB
- **知识图谱**：NetworkX
- **嵌入模型**：简化的自实现嵌入（无需外部依赖）
- **文档处理**：支持多种文档格式

### 前端
- **框架**：React 18
- **UI库**：Ant Design 5.x
- **状态管理**：React Hooks
- **样式**：CSS Modules + Tailwind CSS
- **构建工具**：Vite

### 部署
- **容器化**：Docker + Docker Compose
- **反向代理**：Nginx
- **数据库**：持久化存储

## 项目结构

```
workspace/
├── backend/                 # 后端服务
│   ├── core/               # 核心模块
│   │   ├── rag_engine.py          # RAG引擎
│   │   └── graph_rag_engine.py    # GraphRAG引擎
│   ├── api/                # API路由
│   ├── models/             # 数据模型
│   ├── utils/              # 工具函数
│   ├── config.py           # 配置文件
│   ├── main.py             # 应用入口
│   ├── requirements.txt    # Python依赖
│   └── Dockerfile          # 后端Docker配置
├── frontend/               # 前端应用
│   ├── src/
│   │   ├── components/     # React组件
│   │   ├── pages/          # 页面组件
│   │   ├── services/       # API服务
│   │   ├── styles/         # 样式文件
│   │   └── App.jsx         # 应用入口
│   ├── package.json        # Node依赖
│   ├── vite.config.js      # Vite配置
│   └── Dockerfile          # 前端Docker配置
├── tests/                  # 测试文件
│   ├── test_backend.py     # 后端测试
│   └── test_frontend.py    # 前端测试
├── data/                   # 数据存储
│   ├── chroma/            # 向量数据库
│   └── graph/             # 知识图谱
├── docker-compose.yml      # Docker编排
├── .dockerignore          # Docker忽略文件
├── DEPLOYMENT.md          # 部署指南
├── API_DOCUMENTATION.md   # API文档
└── README.md              # 项目说明
```

## 快速开始

### 方法1：使用Docker（推荐）

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 访问应用
# 前端: http://localhost:3000
# 后端API: http://localhost:8000
# API文档: http://localhost:8000/docs
```

### 方法2：本地开发

#### 后端设置
```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

#### 前端设置
```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

## 核心功能

### 1. RAG检索引擎

- **向量嵌入**：使用简化的嵌入算法
- **相似度搜索**：基于余弦相似度的语义检索
- **文档管理**：支持文档的添加、删除、更新
- **批量处理**：高效的批量文档处理

### 2. GraphRAG检索引擎

- **知识图谱**：基于NetworkX的图结构
- **实体提取**：自动提取文档中的实体
- **关系构建**：构建实体间的关系网络
- **混合检索**：结合图遍历和实体感知的检索

### 3. 智能问答

- **上下文理解**：基于检索结果生成答案
- **多源融合**：结合RAG和GraphRAG的结果
- **引用溯源**：提供答案的来源文档

### 4. 知识管理

- **文档上传**：支持多种文档格式
- **知识入库**：自动处理和索引
- **批量导入**：高效的批量知识添加
- **统计监控**：实时的系统状态监控

## API文档

### 健康检查
```
GET /health
返回：系统健康状态
```

### 添加知识
```
POST /api/v1/knowledge/add
Content-Type: application/json

{
  "text": "知识内容",
  "metadata": {"source": "来源"}
}
```

### 批量添加知识
```
POST /api/v1/knowledge/batch
Content-Type: application/json

[
  {
    "text": "知识1",
    "metadata": {}
  },
  {
    "text": "知识2",
    "metadata": {}
  }
]
```

### 智能问答
```
POST /api/v1/chat
Content-Type: application/json

{
  "query": "用户问题",
  "use_graph": true
}
```

### 获取统计信息
```
GET /api/v1/stats
返回：系统统计数据
```

### 上传文档
```
POST /api/v1/documents/upload
Content-Type: multipart/form-data

file: 文档文件
```

## 测试

### 后端测试
```bash
cd tests
python test_backend.py -v
```

### 前端测试
```bash
cd frontend
npm test
```

### 测试覆盖率
- 后端API测试：6个测试用例，100%通过
- 前端组件测试：主要组件测试
- 集成测试：端到端功能测试

## 部署

### 生产环境部署

1. **使用Docker Compose**
```bash
# 构建生产镜像
docker-compose -f docker-compose.prod.yml build

# 启动生产服务
docker-compose -f docker-compose.prod.yml up -d
```

2. **环境变量配置**
创建`.env`文件：
```env
# 后端配置
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
DEBUG=False

# 前端配置
VITE_API_URL=http://localhost:8000

# 数据库配置
CHROMA_PERSIST_DIR=/app/data/chroma
GRAPH_PERSIST_DIR=/app/data/graph
```

### 性能优化

1. **后端优化**
   - 使用异步处理提高并发性能
   - 实现请求缓存机制
   - 优化数据库查询

2. **前端优化**
   - 代码分割和懒加载
   - 静态资源CDN加速
   - 浏览器缓存策略

## 监控和日志

### 日志管理
- 后端日志：结构化日志输出
- 前端日志：错误捕获和上报
- 系统日志：Docker容器日志

### 性能监控
- API响应时间
- 数据库查询性能
- 资源使用情况

## 故障排查

### 常见问题

1. **后端无法启动**
   - 检查Python版本（需要3.8+）
   - 确认所有依赖已安装
   - 查看日志文件

2. **前端无法访问**
   - 确认后端API正常运行
   - 检查API URL配置
   - 查看浏览器控制台错误

3. **Docker容器失败**
   - 检查Docker版本
   - 确认端口未被占用
   - 查看容器日志

## 贡献指南

### 开发流程
1. Fork项目
2. 创建功能分支
3. 提交代码
4. 创建Pull Request

### 代码规范
- 后端：遵循PEP 8规范
- 前端：遵循Airbnb规范
- 注释：中英文结合

## 许可证

MIT License

## 联系方式

- 项目地址：GitHub Repository
- 问题反馈：Issue Tracker
- 邮箱：project@example.com

---

**最后更新**：2026-01-26
**版本**：1.0.0

