# 🤖 智能客服系统 (Smart Customer Service System)

> 一个基于 RAG 和 GraphRAG 技术的全栈智能客服解决方案

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-brightgreen.svg)
![React](https://img.shields.io/badge/react-18+-61DAFB.svg)

---

## 📋 项目简介

智能客服系统是一个功能完整的全栈应用，融合了先进的 RAG（检索增强生成）和 GraphRAG（图检索增强生成）技术，为企业提供智能、高效的客户服务解决方案。

### ✨ 核心特性

- 🧠 **混合检索引擎**: 结合向量检索和图谱检索，提供更准确的答案
- 🎨 **现代化界面**: 基于 React + Ant Design 的美观用户界面
- 🔐 **完善的认证**: JWT 认证机制，保障系统安全
- 📊 **知识库管理**: 支持文档上传、解析和索引
- 💬 **智能对话**: 多轮对话支持，上下文理解
- 🐳 **Docker 部署**: 一键部署，开箱即用
- 📈 **实时监控**: 详细的日志记录和性能监控

---

## 🏗️ 技术架构

### 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| **前端** | React 18 + Ant Design | 现代化 UI 框架 |
| **状态管理** | Redux Toolkit | 高效的状态管理 |
| **后端** | FastAPI | 高性能异步框架 |
| **关系数据库** | PostgreSQL 15 | 业务数据存储 |
| **图数据库** | Neo4j 5.14 | 知识图谱构建 |
| **向量数据库** | Qdrant | 语义向量检索 |
| **容器化** | Docker + Docker Compose | 便于部署 |

### 系统架构图

```
┌──────────────────────────────────────────────────────────┐
│                      前端界面层                           │
│  React + Ant Design + Redux Toolkit                       │
└─────────────────────┬────────────────────────────────────┘
                      │ HTTP/WebSocket
                      ↓
┌──────────────────────────────────────────────────────────┐
│                      后端服务层                           │
│  FastAPI + Pydantic                                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ 认证服务 │  │ 聊天服务 │  │ 文档服务 │              │
│  └──────────┘  └──────────┘  └──────────┘              │
└─────────┬──────────────┬──────────────┬─────────────────┘
          │              │              │
    ┌─────┴─────┐  ┌─────┴─────┐  ┌────┴─────┐
    ↓           ↓  ↓           ↓  ↓          ↓
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│VectorRAG│ │GraphRAG│ │  PostgreSQL│ │Neo4j │
└────┬───┘ └────┬───┘ └────────┘ └────┬───┘
     │          │                     │
     ↓          ↓                     ↓
┌────────────┐          ┌────────────────┐
│   Qdrant   │          │  知识图谱存储   │
└────────────┘          └────────────────┘
```

---

## 🚀 快速开始

### 环境要求

- Docker & Docker Compose
- Node.js 18+ (本地开发)
- Python 3.11+ (本地开发)

### 使用 Docker 部署（推荐）

1. **克隆项目**
```bash
git clone https://github.com/your-username/smart-customer-service.git
cd smart-customer-service
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件，配置必要的参数
```

3. **启动所有服务**
```bash
docker-compose up -d
```

4. **访问应用**
- 前端界面: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs
- Neo4j 控制台: http://localhost:7474

5. **创建初始用户**
```bash
# 访问 http://localhost:3000/auth
# 注册新用户即可开始使用
```

### 本地开发

#### 后端开发

1. **安装依赖**
```bash
cd backend
pip install -r requirements.txt
```

2. **配置环境**
```bash
cp ../.env.example .env
# 编辑 .env 文件
```

3. **启动数据库服务**
```bash
docker-compose up -d postgres neo4j qdrant
```

4. **运行后端**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端开发

1. **安装依赖**
```bash
cd frontend
npm install
```

2. **启动开发服务器**
```bash
npm start
```

3. **访问应用**
打开浏览器访问 http://localhost:3000

---

## 📚 功能说明

### 1. 用户认证
- 用户注册和登录
- JWT Token 认证
- 会话保持和自动刷新

### 2. 智能对话
- 多轮对话支持
- 上下文理解
- 消息历史记录
- 实时流式响应

### 3. 混合检索 RAG
- **向量检索**: 基于语义相似度的文档检索
- **图谱检索**: 基于实体关系的知识推理
- **混合模式**: 智能融合两种检索结果

### 4. 知识库管理
- 文档上传（支持 TXT, MD, PDF, DOC, DOCX）
- 文档解析和分块
- 向量化索引
- 知识图谱构建
- 文档状态跟踪

### 5. 会话管理
- 创建和管理会话
- 会话历史查询
- 会话标题自动生成

---

## 🔧 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 | 必需 |
|--------|------|--------|------|
| `SECRET_KEY` | JWT 密钥 | - | ✅ |
| `DATABASE_URL` | PostgreSQL 连接字符串 | - | ✅ |
| `NEO4J_URI` | Neo4j 连接地址 | bolt://neo4j:7687 | ✅ |
| `NEO4J_USER` | Neo4j 用户名 | neo4j | ✅ |
| `NEO4J_PASSWORD` | Neo4j 密码 | - | ✅ |
| `QDRANT_HOST` | Qdrant 主机 | qdrant | ✅ |
| `QDRANT_PORT` | Qdrant 端口 | 6333 | ✅ |
| `OPENAI_API_KEY` | OpenAI API 密钥 | - | ❌ |

### RAG 配置

在 `.env` 文件中可以配置 RAG 相关参数：

```env
# 向量检索配置
VECTOR_TOP_K=5
VECTOR_SCORE_THRESHOLD=0.5

# 图谱检索配置
GRAPH_TOP_K=5
GRAPH_ENTITY_TYPE=default

# 混合检索配置
HYBRID_TOP_K=10
HYBRID_VECTOR_WEIGHT=0.6
HYBRID_GRAPH_WEIGHT=0.4
```

---

## 🧪 测试

### 运行后端测试

```bash
cd backend
pytest tests/ -v --cov=app --cov-report=html
```

### 运行前端测试

```bash
cd frontend
npm test
```

---

## 📖 API 文档

启动后端服务后，访问以下地址查看完整 API 文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 核心 API 端点

| 方法 | 端点 | 说明 |
|------|------|------|
| POST | `/api/v1/auth/register` | 用户注册 |
| POST | `/api/v1/auth/login` | 用户登录 |
| POST | `/api/v1/chat/chat` | 发送消息 |
| GET | `/api/v1/chat/conversations` | 获取会话列表 |
| POST | `/api/v1/documents/upload` | 上传文档 |
| GET | `/api/v1/documents` | 获取文档列表 |

---

## 🎯 使用示例

### 1. 创建会话并发送消息

```javascript
// 前端示例
const response = await fetch('/api/v1/chat/chat', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${token}`
  },
  body: JSON.stringify({
    message: '如何使用这个系统？',
    conversation_id: null,
    use_rag: true,
    rag_type: 'hybrid'
  })
});

const data = await response.json();
console.log(data.answer);
```

### 2. 上传文档

```javascript
const formData = new FormData();
formData.append('file', file);

const response = await fetch('/api/v1/documents/upload', {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${token}`
  },
  body: formData
});

const data = await response.json();
console.log('文档上传成功:', data);
```

---

## 🛠️ 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查 Docker 容器是否正常运行
   - 验证环境变量配置是否正确
   - 查看日志: `docker-compose logs postgres`

2. **Neo4j 无法访问**
   - 确认 Neo4j 容器已启动
   - 检查密码配置是否正确
   - 访问 http://localhost:7474 验证连接

3. **Qdrant 连接超时**
   - 检查 Qdrant 服务状态
   - 验证端口是否被占用
   - 查看日志: `docker-compose logs qdrant`

4. **前端无法连接后端**
   - 确认后端服务已启动
   - 检查 CORS 配置
   - 验证 API 地址配置

### 查看日志

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f frontend
```

---

## 📂 项目结构

```
smart-customer-service/
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── api/               # API 路由
│   │   ├── core/              # 核心配置
│   │   ├── models/            # 数据模型
│   │   ├── services/          # 业务逻辑
│   │   │   ├── rag/           # RAG 服务
│   │   │   └── graphrag/      # GraphRAG 服务
│   │   └── utils/             # 工具函数
│   ├── tests/                 # 测试文件
│   ├── requirements.txt       # Python 依赖
│   └── Dockerfile
├── frontend/                   # 前端代码
│   ├── src/
│   │   ├── components/        # React 组件
│   │   ├── pages/             # 页面组件
│   │   ├── store/             # Redux 状态
│   │   └── utils/             # 工具函数
│   ├── package.json           # Node 依赖
│   └── Dockerfile
├── docker-compose.yml          # Docker 编排
├── .env.example               # 环境变量模板
└── README.md
```

---

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出改进建议！

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Python Web 框架
- [React](https://reactjs.org/) - 用于构建用户界面的 JavaScript 库
- [Ant Design](https://ant.design/) - 企业级 UI 设计语言
- [Qdrant](https://qdrant.tech/) - 高性能向量搜索引擎
- [Neo4j](https://neo4j.com/) - 图数据库平台

---

## 📞 联系方式

- 项目主页: [GitHub Repository](https://github.com/your-username/smart-customer-service)
- 问题反馈: [Issues](https://github.com/your-username/smart-customer-service/issues)

---

**⭐ 如果这个项目对你有帮助，请给一个 Star！**

