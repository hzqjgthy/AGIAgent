# 智能客服系统 - Intelligent Customer Service

基于 RAG 和 GraphRAG 技术的全栈智能客服系统，提供强大的知识检索和对话能力。

## 🌟 项目特性

- **RAG 技术**: 使用向量数据库进行语义检索，提供准确的文档匹配
- **GraphRAG 技术**: 结合知识图谱，理解实体关系和上下文
- **混合模式**: 智能切换 RAG 和 GraphRAG，优化回答质量
- **实时通信**: 基于 WebSocket 的实时对话功能
- **知识管理**: 完整的知识库管理系统，支持文档上传和管理
- **管理后台**: 用户管理、对话管理、系统监控
- **Docker 部署**: 一键部署所有服务

## 📋 技术栈

### 后端
- **框架**: FastAPI
- **数据库**: PostgreSQL (主数据库), Neo4j (图数据库)
- **向量数据库**: ChromaDB
- **缓存**: Redis
- **LLM**: OpenAI GPT / LangChain
- **部署**: Docker + Docker Compose

### 前端
- **框架**: React 18 + TypeScript
- **构建工具**: Vite
- **UI 组件**: Ant Design
- **路由**: React Router
- **HTTP 客户端**: Axios
- **WebSocket**: 原生 WebSocket API

## 🚀 快速开始

### 前置要求

- Docker 20.10+
- Docker Compose 2.0+
- (可选) Python 3.12+, Node.js 18+

### 使用 Docker Compose 启动

1. **克隆项目**
```bash
git clone <repository-url>
cd intelligent-customer-service
```

2. **配置环境变量**
```bash
# 复制环境变量模板
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env

# 编辑 backend/.env，填入必要的配置
# 最重要的是设置 OPENAI_API_KEY
```

3. **启动所有服务**
```bash
docker-compose up -d
```

4. **访问应用**
- 前端界面: http://localhost:3000
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs
- Neo4j 浏览器: http://localhost:7474

### 本地开发

#### 后端开发

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 文件

# 运行数据库（使用 Docker）
docker-compose up -d postgres neo4j redis

# 启动应用
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端开发

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 访问 http://localhost:3000
```

## 📁 项目结构

```
intelligent-customer-service/
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── api/               # API 路由
│   │   ├── core/              # 核心配置
│   │   ├── database/          # 数据库连接
│   │   ├── models/            # 数据模型
│   │   ├── services/          # 业务逻辑
│   │   │   ├── rag/           # RAG 服务
│   │   │   └── graphrag/      # GraphRAG 服务
│   │   └── utils/             # 工具函数
│   ├── tests/                 # 测试文件
│   ├── main.py                # 应用入口
│   ├── Dockerfile             # Docker 配置
│   └── requirements.txt       # Python 依赖
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── components/        # React 组件
│   │   ├── pages/             # 页面组件
│   │   ├── services/          # API 服务
│   │   ├── App.tsx            # 主应用
│   │   └── main.tsx           # 入口文件
│   ├── Dockerfile             # Docker 配置
│   ├── nginx.conf             # Nginx 配置
│   └── package.json           # Node 依赖
├── docker-compose.yml          # Docker Compose 配置
└── README.md                   # 项目说明
```

## 🔧 配置说明

### 后端环境变量 (backend/.env)

```bash
# 数据库配置
DATABASE_URL=postgresql://postgres:password@localhost:5432/intelligent_customer_service

# Neo4j 图数据库
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password

# OpenAI API (必需)
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-3.5-turbo

# 向量检索配置
VECTOR_TOP_K=5
VECTOR_SIMILARITY_THRESHOLD=0.7

# GraphRAG 配置
GRAPH_TOP_K=10
GRAPH_DEPTH=2
```

### 前端环境变量 (frontend/.env)

```bash
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
VITE_ENABLE_GRAPHRAG=true
```

## 🧪 测试

### 后端测试
```bash
cd backend
pytest tests/ -v --cov=app
```

### 前端测试
```bash
cd frontend
npm test
```

## 📊 核心功能

### 1. 智能对话
- 支持 RAG 和 GraphRAG 两种检索模式
- 实时流式响应
- 上下文记忆

### 2. 知识库管理
- 文档上传 (TXT, MD, PDF, DOCX)
- 向量化处理
- 知识图谱构建
- 搜索和删除

### 3. 管理后台
- 用户管理
- 对话历史查看
- 系统统计
- 配置管理

## 🔐 安全说明

- 请勿将 `.env` 文件提交到版本控制
- 生产环境请修改默认密码
- 配置适当的 CORS 策略
- 启用 HTTPS

## 📈 性能优化

- Redis 缓存常见查询
- 向量数据库索引优化
- 异步处理文档上传
- WebSocket 连接池

## 🐛 故障排查

### 数据库连接失败
```bash
# 检查 Docker 容器状态
docker-compose ps

# 查看日志
docker-compose logs postgres
docker-compose logs neo4j
```

### API 调用失败
```bash
# 检查后端日志
docker-compose logs backend

# 确认环境变量配置
docker-compose exec backend env
```

### 前端无法连接
```bash
# 检查网络配置
# 确认 CORS 配置
# 验证代理设置
```

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 📞 联系方式

如有问题，请提交 Issue 或联系维护者。

---

**注意**: 本项目需要 OpenAI API Key 才能正常运行。请确保在 `.env` 文件中正确配置。

