# 智能客服系统

基于 RAG (Retrieval-Augmented Generation) 和 GraphRAG 技术的企业级智能客服系统。

## 🌟 核心特性

### 技术亮点
- **RAG (检索增强生成)**: 使用向量数据库实现高效的语义检索
- **GraphRAG (图谱增强检索)**: 结合知识图谱的多跳推理能力
- **混合检索**: 同时支持向量检索和图谱检索，提供更准确的答案
- **全栈开发**: React 18 + TypeScript + FastAPI + Python 3.12
- **容器化部署**: 完整的 Docker Compose 配置，一键启动

### 功能模块
1. **用户认证**: JWT 认证、用户注册登录
2. **智能对话**: 基于 RAG 和 GraphRAG 的问答系统
3. **文档管理**: 支持多种格式文档的上传、解析、向量化
4. **知识图谱**: 实体提取、关系构建、图谱可视化
5. **对话历史**: 完整的会话管理和历史记录

## 🏗️ 技术架构

### 前端技术栈
- **框架**: React 18 + TypeScript
- **构建工具**: Vite 5
- **UI 组件**: Ant Design 5
- **状态管理**: Zustand
- **路由**: React Router 6
- **HTTP 客户端**: Axios
- **Markdown 渲染**: react-markdown

### 后端技术栈
- **框架**: FastAPI
- **异步**: asyncio + uvicorn
- **ORM**: SQLAlchemy 2.0 (async)
- **认证**: JWT (python-jose)
- **密码加密**: bcrypt

### 数据存储
- **关系数据库**: PostgreSQL 15
- **向量数据库**: ChromaDB
- **图数据库**: Neo4j 5.x
- **缓存**: Redis 7

### AI/ML
- **LLM**: OpenAI GPT / Anthropic Claude
- **Embedding**: OpenAI Embeddings / Sentence Transformers
- **框架**: LangChain + LlamaIndex
- **向量检索**: FAISS + ChromaDB

## 📁 项目结构

```
intelligent-customer-service/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── api/               # API 路由
│   │   │   └── v1/
│   │   │       ├── endpoints/  # 端点实现
│   │   │       │   ├── auth.py       # 认证
│   │   │       │   ├── chat.py       # 对话
│   │   │       │   ├── documents.py  # 文档
│   │   │       │   └── knowledge.py  # 知识图谱
│   │   ├── core/              # 核心配置
│   │   │   ├── config.py      # 配置管理
│   │   │   └── security.py    # 安全相关
│   │   ├── models/            # 数据模型
│   │   │   ├── user.py
│   │   │   ├── document.py
│   │   │   ├── conversation.py
│   │   │   └── knowledge.py
│   │   ├── schemas/           # Pydantic 模式
│   │   ├── services/          # 业务服务
│   │   │   ├── rag/           # RAG 服务
│   │   │   ├── llm/           # LLM 服务
│   │   │   └── graph_rag/     # GraphRAG 服务
│   │   └── main.py            # 应用入口
│   ├── tests/                 # 测试文件
│   ├── requirements.txt       # Python 依赖
│   └── pytest.ini            # 测试配置
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── components/        # React 组件
│   │   │   └── AppLayout.tsx  # 主布局
│   │   ├── pages/             # 页面组件
│   │   │   ├── LoginPage.tsx
│   │   │   ├── ChatPage.tsx
│   │   │   ├── DocumentsPage.tsx
│   │   │   └── KnowledgePage.tsx
│   │   ├── services/          # API 服务
│   │   │   ├── api.ts
│   │   │   ├── authService.ts
│   │   │   ├── chatService.ts
│   │   │   ├── documentService.ts
│   │   │   └── knowledgeService.ts
│   │   ├── store/             # 状态管理
│   │   │   └── authStore.ts
│   │   ├── types/             # TypeScript 类型
│   │   │   └── index.ts
│   │   ├── App.tsx            # 根组件
│   │   └── main.tsx           # 入口文件
│   ├── package.json           # Node 依赖
│   ├── vite.config.ts         # Vite 配置
│   └── vitest.config.ts       # Vitest 配置
├── docker/                     # Docker 配置
│   ├── docker-compose.yml     # 服务编排
│   ├── Dockerfile.backend     # 后端镜像
│   └── Dockerfile.frontend    # 前端镜像
└── docs/                       # 文档目录
    ├── API.md                 # API 文档
    ├── DEPLOYMENT.md          # 部署文档
    └── DEVELOPMENT.md         # 开发文档
```

## 🚀 快速开始

### 前置要求
- Docker & Docker Compose
- Node.js 18+ (本地开发)
- Python 3.12+ (本地开发)

### 使用 Docker 启动（推荐）

1. **克隆项目**
```bash
git clone <repository-url>
cd intelligent-customer-service
```

2. **配置环境变量**
```bash
cp docker/.env.example docker/.env
# 编辑 docker/.env，配置必要的变量
```

3. **启动所有服务**
```bash
cd docker
docker-compose up -d
```

4. **访问应用**
- 前端: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs
- Neo4j: http://localhost:7474
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### 本地开发

#### 后端开发
```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 设置环境变量
export DATABASE_URL="postgresql+asyncpg://user:pass@localhost:5432/dbname"
export OPENAI_API_KEY="your-api-key"
export NEO4J_URI="bolt://localhost:7687"
export NEO4J_USER="neo4j"
export NEO4J_PASSWORD="password"

# 运行应用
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

## 🧪 测试

### 后端测试
```bash
cd backend

# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=app --cov-report=html

# 运行特定测试
pytest tests/test_api.py::TestAuthEndpoints::test_login
```

### 前端测试
```bash
cd frontend

# 运行测试
npm run test

# 运行测试并生成覆盖率报告
npm run test:coverage
```

## 📖 API 文档

启动后端服务后，访问以下地址查看完整 API 文档：

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 核心 API 端点

#### 认证
- `POST /api/v1/auth/register` - 用户注册
- `POST /api/v1/auth/login` - 用户登录
- `GET /api/v1/auth/me` - 获取当前用户

#### 对话
- `POST /api/v1/chat/message` - 发送消息
- `GET /api/v1/conversations` - 获取对话列表
- `GET /api/v1/chat/history` - 获取对话历史

#### 文档
- `POST /api/v1/documents/upload` - 上传文档
- `GET /api/v1/documents` - 获取文档列表
- `DELETE /api/v1/documents/{id}` - 删除文档

#### 知识图谱
- `GET /api/v1/knowledge/stats` - 获取图谱统计
- `GET /api/v1/knowledge/entities` - 搜索实体
- `POST /api/v1/knowledge/extract` - 提取实体和关系

## 🔧 配置说明

### 后端配置

主要配置文件：`backend/app/core/config.py`

```python
# 数据库配置
DATABASE_URL: str = "postgresql+asyncpg://user:pass@localhost:5432/dbname"

# Neo4j 配置
NEO4J_URI: str = "bolt://localhost:7687"
NEO4J_USER: str = "neo4j"
NEO4J_PASSWORD: str = "password"

# OpenAI 配置
OPENAI_API_KEY: str = "your-api-key"
OPENAI_MODEL: str = "gpt-4"

# Redis 配置
REDIS_URL: str = "redis://localhost:6379/0"

# JWT 配置
SECRET_KEY: str = "your-secret-key"
ALGORITHM: str = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
```

### 前端配置

主要配置文件：`frontend/src/services/api.ts`

```typescript
const api = axios.create({
  baseURL: '/api/v1',  // 通过 Vite 代理到后端
  timeout: 30000
})
```

## 🎯 使用指南

### 1. 用户注册和登录
- 访问 http://localhost:3000
- 点击"注册"创建账户
- 使用用户名和密码登录

### 2. 上传文档
- 进入"文档管理"页面
- 点击"上传文档"按钮
- 支持 TXT, PDF, DOC, DOCX, MD 格式
- 文档将自动解析、分块并存储到向量数据库

### 3. 智能对话
- 进入"智能对话"页面
- 输入问题并点击发送
- 系统会使用 RAG 和 GraphRAG 检索相关内容
- 查看参考文档和图谱实体

### 4. 知识图谱管理
- 进入"知识图谱"页面
- 查看图谱统计信息
- 搜索实体
- 从文本提取实体和关系
- 手动添加实体

## 🔍 RAG 和 GraphRAG 工作原理

### RAG (检索增强生成)
1. **文档处理**: 上传的文档被分割成小块
2. **向量化**: 使用 Embedding 模型将文本块转换为向量
3. **存储**: 向量存储在 ChromaDB 中
4. **检索**: 用户查询时，找到最相似的文本块
5. **生成**: 将检索到的上下文传递给 LLM 生成答案

### GraphRAG (图谱增强检索)
1. **实体提取**: 使用 LLM 从文本中提取实体和关系
2. **图谱构建**: 在 Neo4j 中构建知识图谱
3. **图遍历**: 执行多跳查询找到相关实体
4. **上下文融合**: 将图上下文与向量检索结果融合
5. **增强生成**: 使用丰富的上下文生成更准确的答案

## 🐳 Docker 服务说明

### docker-compose.yml 服务列表

| 服务 | 端口 | 说明 |
|------|------|------|
| frontend | 3000 | React 前端应用 |
| backend | 8000 | FastAPI 后端服务 |
| postgres | 5432 | PostgreSQL 数据库 |
| neo4j | 7474, 7687 | Neo4j 图数据库 |
| redis | 6379 | Redis 缓存 |
| chromadb | 8001 | ChromaDB 向量数据库 |

### 常用 Docker 命令

```bash
# 启动所有服务
docker-compose up -d

# 停止所有服务
docker-compose down

# 查看日志
docker-compose logs -f backend

# 重启特定服务
docker-compose restart backend

# 进入容器
docker-compose exec backend bash

# 清理所有数据（谨慎使用）
docker-compose down -v
```

## 📊 性能优化

### 后端优化
- 使用异步 I/O 提高并发性能
- Redis 缓存热点数据
- 数据库连接池管理
- 向量检索优化（FAISS 索引）

### 前端优化
- 代码分割和懒加载
- 虚拟滚动处理长列表
- 防抖和节流优化请求
- 状态持久化

## 🔒 安全特性

- JWT 认证和授权
- 密码 bcrypt 加密
- CORS 配置
- SQL 注入防护（ORM）
- XSS 防护（React 自动转义）

## 🤝 贡献指南

欢迎贡献！请遵循以下步骤：

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📝 许可证

本项目采用 MIT 许可证。

## 🙏 致谢

- FastAPI
- React
- Ant Design
- LangChain
- ChromaDB
- Neo4j
- OpenAI

## 📧 联系方式

如有问题或建议，请提交 Issue 或 Pull Request。

