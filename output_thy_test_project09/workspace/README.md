# 智能客服系统

## 项目简介
这是一个基于RAG（检索增强生成）和GraphRAG（图检索增强生成）技术的智能客服系统，提供全栈解决方案，支持Docker容器化部署。

## 核心特性

### 智能问答
- 基于RAG的文档检索
- 基于GraphRAG的知识图谱推理
- 多轮对话上下文管理
- 实时响应

### 知识管理
- 文档上传和处理
- 自动知识图谱构建
- 向量化和索引
- 知识库管理

### 管理后台
- 对话历史查看
- 性能监控
- 用户管理
- 知识库维护

## 技术架构

```
┌─────────────────────────────────────────────────┐
│                  前端层 (React)                  │
│  - 聊天界面  - 管理后台  - 数据可视化             │
└─────────────────────────────────────────────────┘
                        ↕
┌─────────────────────────────────────────────────┐
│              API网关层 (FastAPI)                 │
│  - REST API  - WebSocket  - 认证授权             │
└─────────────────────────────────────────────────┘
                        ↕
┌─────────────────────────────────────────────────┐
│               业务逻辑层                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │   RAG    │  │ GraphRAG │  │对话管理器 │       │
│  └──────────┘  └──────────┘  └──────────┘       │
└─────────────────────────────────────────────────┘
                        ↕
┌─────────────────────────────────────────────────┐
│               数据层                             │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐         │
│  │ Neo4j   │  │ChromaDB │  │PostgreSQL│         │
│  │知识图谱  │  │向量数据库│  │   用户数据 │        │
│  └─────────┘  └─────────┘  └─────────┘         │
└─────────────────────────────────────────────────┘
```

## 快速开始

### 环境要求
- Docker 20.10+
- Docker Compose 2.0+
- Node.js 18+ (开发环境)
- Python 3.12+ (开发环境)

### 使用Docker启动

```bash
# 克隆项目
git clone <repository-url>
cd intelligent-customer-service

# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 访问应用
# 前端: http://localhost:3000
# 后端API: http://localhost:8000
# API文档: http://localhost:8000/docs
```

### 手动部署（开发环境）

#### 后端设置
```bash
cd backend
pip install -r requirements.txt
# 配置.env文件
uvicorn main:app --reload
```

#### 前端设置
```bash
cd frontend
npm install
npm start
```

## 配置说明

### 环境变量
创建`.env`文件并配置以下变量：

```env
# API配置
OPENAI_API_KEY=your_openai_api_key
OPENAI_API_BASE=https://api.openai.com/v1

# 数据库配置
NEO4J_URI=bolt://neo4j:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
CHROMA_HOST=chromadb
CHROMA_PORT=8000
DATABASE_URL=postgresql://user:password@postgres:5432/customer_service

# 服务端口
BACKEND_PORT=8000
FRONTEND_PORT=3000
```

## 功能模块

### 1. RAG检索引擎
- 文档分块和向量化
- 语义相似度搜索
- 混合检索（稠密+稀疏）

### 2. GraphRAG检索引擎
- 实体识别和关系抽取
- 知识图谱构建
- 图遍历和推理
- 子图检索

### 3. 对话管理
- 多轮对话上下文
- 意图识别
- 情感分析
- 答案生成

### 4. 前端界面
- 现代化聊天界面
- 响应式设计
- 实时消息推送
- 丰富的交互体验

## 测试

```bash
# 运行所有测试
docker-compose exec backend pytest

# 前端测试
docker-compose exec frontend npm test

# 集成测试
docker-compose exec backend pytest tests/integration/
```

## 项目结构

```
intelligent-customer-service/
├── backend/                 # 后端代码
│   ├── app/                # 应用核心
│   │   ├── api/           # API路由
│   │   ├── core/          # 核心配置
│   │   ├── models/        # 数据模型
│   │   ├── services/      # 业务服务
│   │   │   ├── rag/       # RAG服务
│   │   │   ├── graphrag/  # GraphRAG服务
│   │   │   └── chat/      # 聊天服务
│   │   └── utils/         # 工具函数
│   ├── tests/             # 测试代码
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/               # 前端代码
│   ├── src/
│   │   ├── components/    # React组件
│   │   ├── pages/         # 页面
│   │   ├── services/      # API服务
│   │   └── utils/         # 工具函数
│   ├── public/
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml      # Docker编排
├── .env.example           # 环境变量示例
└── README.md
```

## 性能优化

- 向量数据库索引优化
- 知识图谱查询优化
- API响应缓存
- 前端资源压缩
- CDN部署

## 安全性

- JWT身份认证
- API限流
- CORS配置
- 输入验证
- SQL/NoSQL注入防护

## 监控和日志

- 应用性能监控
- 错误追踪
- 访问日志
- 业务指标统计

## 贡献指南

欢迎提交Issue和Pull Request！

## 许可证

MIT License

## 联系方式

- 项目维护者：开发团队
- Email: support@example.com

---

**注意**: 这是一个演示项目，生产环境使用前请进行充分测试和安全审计。

