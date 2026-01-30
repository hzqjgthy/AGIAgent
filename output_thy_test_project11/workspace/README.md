# 智能客服系统 (Smart Customer Service System)

一个基于 RAG (检索增强生成) 和 GraphRAG (知识图谱增强检索) 的全栈智能客服系统，提供高效的智能对话、知识库管理和数据分析能力。

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.12+-green.svg)
![React](https://img.shields.io/badge/react-18+-blue.svg)

## 📋 目录

- [功能特性](#功能特性)
- [技术架构](#技术架构)
- [快速开始](#快速开始)
- [项目结构](#项目结构)
- [API文档](#api文档)
- [配置说明](#配置说明)
- [测试指南](#测试指南)
- [部署指南](#部署指南)
- [开发指南](#开发指南)

## 🚀 功能特性

### 核心功能

#### 1. 智能对话
- ✅ 实时对话界面
- ✅ 多会话管理
- ✅ 历史记录查询
- ✅ 流式响应支持
- ✅ 上下文理解

#### 2. RAG 检索增强
- ✅ 文档向量化存储 (ChromaDB)
- ✅ 语义相似度检索
- ✅ 多文档混合检索
- ✅ 智能文本分块
- ✅ 检索结果重排序

#### 3. GraphRAG 知识图谱
- ✅ 实体关系提取
- ✅ 知识图谱构建 (NetworkX + Neo4j)
- ✅ 图遍历查询
- ✅ 子图可视化
- ✅ 混合检索增强
- ✅ 最短路径分析

#### 4. 知识库管理
- ✅ 文档上传 (PDF/TXT/MD/DOCX)
- ✅ 文档解析与预处理
- ✅ 文档状态跟踪
- ✅ 批量操作支持
- ✅ 重复检测 (Hash)

#### 5. 数据看板
- ✅ 实时统计数据
- ✅ 热门查询分析
- ✅ 用户行为追踪
- ✅ 系统状态监控

### 技术亮点

- 🎯 **双引擎检索**: 结合向量检索和图谱检索，提升召回率
- 🧠 **智能分块**: 优化的文本切分策略，保持语义完整性
- 📊 **图谱可视化**: 直观展示知识关系网络
- 🔄 **实时处理**: 异步文档处理，不阻塞用户操作
- 🐳 **容器化部署**: Docker Compose 一键部署
- 🔒 **安全认证**: JWT 令牌认证机制

## 🏗️ 技术架构

### 后端技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| 框架 | FastAPI | 高性能异步 Web 框架 |
| 数据库 | PostgreSQL | 关系型数据库 |
| 缓存 | Redis | 内存数据库缓存 |
| 向量库 | ChromaDB | 向量相似度检索 |
| 图数据库 | Neo4j | 图数据存储与查询 |
| 图计算 | NetworkX | 图算法与分析 |
| NLP | LangChain | LLM 应用框架 |
| 向量模型 | HuggingFace Embeddings | 多语言文本向量化 |
| 认证 | JWT | 令牌认证 |

### 前端技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| 框架 | React 18 | UI 框架 |
| 语言 | TypeScript | 类型安全 |
| 路由 | React Router v6 | 客户端路由 |
| 状态管理 | Zustand | 轻量级状态管理 |
| 数据请求 | TanStack Query | 服务器状态管理 |
| HTTP客户端 | Axios | HTTP 请求库 |
| UI组件 | Tailwind CSS | 实用优先 CSS 框架 |
| 图标 | Lucide React | 图标库 |

## 🚀 快速开始

### 环境要求

- Docker & Docker Compose
- Python 3.12+ (本地开发)
- Node.js 20+ (本地开发)

### Docker 部署 (推荐)

1. **克隆项目**

```bash
git clone <repository-url>
cd smart-customer-service
```

2. **配置环境变量**

```bash
cp .env.example .env
# 编辑 .env 文件，配置必要的参数
```

3. **启动服务**

```bash
docker-compose up -d
```

4. **访问应用**

- 前端: http://localhost
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs
- Neo4j: http://localhost:7474

### 本地开发

#### 后端开发

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端开发

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

## 📁 项目结构

```
smart-customer-service/
├── backend/                  # 后端应用
│   ├── app/
│   │   ├── api/             # API 路由
│   │   │   └── v1/
│   │   │       ├── chat.py  # 对话接口
│   │   │       └── knowledge.py  # 知识库接口
│   │   ├── core/            # 核心配置
│   │   │   └── config.py
│   │   ├── models/          # 数据模型
│   │   │   ├── database.py
│   │   │   └── models.py
│   │   ├── services/        # 业务服务
│   │   │   ├── rag/         # RAG 服务
│   │   │   │   └── rag_service.py
│   │   │   └── graph/       # GraphRAG 服务
│   │   │       └── graphrag_service.py
│   │   └── main.py          # 应用入口
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                 # 前端应用
│   ├── src/
│   │   ├── components/      # UI 组件
│   │   ├── pages/           # 页面
│   │   │   ├── ChatPage.tsx
│   │   │   ├── KnowledgePage.tsx
│   │   │   ├── GraphPage.tsx
│   │   │   └── DashboardPage.tsx
│   │   ├── services/        # API 服务
│   │   │   ├── api.ts
│   │   │   ├── chatService.ts
│   │   │   └── knowledgeService.ts
│   │   ├── store/           # 状态管理
│   │   │   └── chatStore.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── docker-compose.yml        # Docker 编排
├── .env.example             # 环境变量模板
└── README.md
```

## 📖 API 文档

启动后端服务后，访问以下地址查看完整 API 文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 核心 API 端点

#### 对话管理

```http
POST   /api/v1/chat/conversations     # 创建会话
GET    /api/v1/chat/conversations     # 获取会话列表
POST   /api/v1/chat/messages          # 发送消息
GET    /api/v1/chat/messages/:id      # 获取消息列表
DELETE /api/v1/chat/conversations/:id # 删除会话
```

#### 知识库管理

```http
POST   /api/v1/knowledge/upload       # 上传文档
GET    /api/v1/knowledge/documents    # 获取文档列表
DELETE /api/v1/knowledge/documents/:id # 删除文档
POST   /api/v1/knowledge/search       # 搜索知识
```

#### 知识图谱

```http
GET    /api/v1/knowledge/graph/stats  # 获取统计信息
GET    /api/v1/knowledge/graph/search # 图谱搜索
GET    /api/v1/knowledge/graph/subgraph # 获取子图
```

## ⚙️ 配置说明

### 环境变量

主要配置项（参见 `.env.example`）：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `POSTGRES_HOST` | PostgreSQL 主机 | localhost |
| `POSTGRES_PORT` | PostgreSQL 端口 | 5432 |
| `REDIS_HOST` | Redis 主机 | localhost |
| `NEO4J_URI` | Neo4j 连接 URI | bolt://localhost:7687 |
| `OPENAI_API_KEY` | OpenAI API 密钥 | - |
| `SECRET_KEY` | JWT 密钥 | - |

### 向量模型配置

默认使用 `paraphrase-multilingual-MiniLM-L12-v2` 模型，支持多语言文本向量化。

## 🧪 测试指南

### 后端测试

```bash
cd backend

# 运行单元测试
pytest tests/

# 运行测试并生成覆盖率报告
pytest --cov=app tests/
```

### 前端测试

```bash
cd frontend

# 运行测试
npm test

# 构建
npm run build
```

## 🔧 部署指南

### 生产环境部署

1. **修改环境变量**

```bash
# 设置强密码和密钥
SECRET_KEY=<your-strong-secret-key>
POSTGRES_PASSWORD=<strong-password>
NEO4J_PASSWORD=<strong-password>
```

2. **使用 Docker Compose 部署**

```bash
docker-compose -f docker-compose.yml up -d
```

3. **配置反向代理** (Nginx 示例)

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:80;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### 扩展性配置

- **数据库连接池**: 根据负载调整 SQLAlchemy 配置
- **Redis 集群**: 生产环境建议使用 Redis Cluster
- **Neo4j 集群**: 高可用场景使用 Neo4j Causal Cluster

## 🛠️ 开发指南

### 添加新的 API 端点

1. 在 `backend/app/api/v1/` 创建路由文件
2. 在 `backend/app/main.py` 注册路由
3. 在 `frontend/src/services/` 添加对应的服务函数

### 添加新的页面

1. 在 `frontend/src/pages/` 创建页面组件
2. 在 `frontend/src/App.tsx` 添加路由
3. 在导航组件中添加入口

### 代码规范

- **Python**: 遵循 PEP 8 规范
- **TypeScript**: 遵循 ESLint 配置
- **Git**: 使用 Conventional Commits 规范

## 📊 系统监控

### 日志位置

- 后端日志: `backend/logs/`
- 容器日志: `docker-compose logs -f [service-name]`

### 健康检查

```bash
curl http://localhost:8000/health
```

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📝 许可证

本项目采用 MIT 许可证 - 详见 LICENSE 文件

## 👥 作者

您的团队名称

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/)
- [React](https://react.dev/)
- [LangChain](https://langchain.com/)
- [ChromaDB](https://www.trychroma.com/)
- [Neo4j](https://neo4j.com/)

---

如有问题或建议，请提交 Issue 或联系维护者。
