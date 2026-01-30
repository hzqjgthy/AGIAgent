# 🤖 智能客服系统 (Intelligent Customer Service System)

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.12+-green.svg)
![React](https://img.shields.io/badge/react-18.2.0-cyan.svg)
![License](https://img.shields.io/badge/license-MIT-yellow.svg)

**基于 RAG 和 GraphRAG 的企业级智能客服解决方案**

[功能特性](#功能特性) • [快速开始](#快速开始) • [架构设计](#架构设计) • [API文档](#api文档) • [部署指南](#部署指南)

</div>

---

## 📋 项目简介

这是一个功能完整、技术先进的企业级智能客服系统，结合了 **RAG (检索增强生成)** 和 **GraphRAG (知识图谱增强)** 技术，能够提供准确、智能、上下文感知的客户服务体验。

### 🎯 核心优势

- **🔍 智能检索**: 结合向量检索和图谱检索，提供精准的知识匹配
- **🧠 知识图谱**: 自动构建实体关系网络，支持复杂推理
- **💬 多轮对话**: 具备完整的对话记忆和上下文理解能力
- **📚 知识管理**: 支持多种文档格式，自动化处理和索引
- **🎨 现代界面**: 基于 React + Ant Design 的美观用户界面
- **🐳 容器化**: 完整的 Docker 部署方案，一键启动
- **🧪 全面测试**: 包含单元测试、集成测试和端到端测试

---

## ✨ 功能特性

### 🤖 智能对话
- ✅ 基于 GPT 的自然语言理解与生成
- ✅ 多轮对话上下文管理
- ✅ 流式回复，实时展示
- ✅ 对话历史记录与搜索
- ✅ 用户反馈与评分系统

### 🔍 RAG 检索引擎
- ✅ 向量相似度检索 (ChromaDB/FAISS)
- ✅ 混合检索 (Dense + Sparse)
- ✅ MMR (最大边际相关性) 搜索
- ✅ BM25 稀疏检索
- ✅ 自定义分块策略

### 🕸️ GraphRAG 知识图谱
- ✅ 实体自动提取
- ✅ 关系自动识别
- ✅ 图谱遍历查询
- ✅ 最短路径发现
- ✅ 相似实体推荐
- ✅ 可视化图谱展示

### 📚 知识库管理
- ✅ 支持多种格式 (PDF, TXT, MD, DOCX)
- ✅ 自动文档解析与分块
- ✅ 向量化与图谱构建
- ✅ 批量文档上传
- ✅ 知识库搜索与预览
- ✅ 文档状态监控

### 👤 用户系统
- ✅ 用户注册与登录
- ✅ JWT 认证授权
- ✅ 角色权限管理
- ✅ 个人资料管理

---

## 🏗️ 技术架构

### 系统架构图

```
┌─────────────────────────────────────────────────────────┐
│                    前端层 (Frontend)                      │
│  React 18 + TypeScript + Ant Design + Socket.io-client   │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│                   API 网关层 (Nginx)                      │
│           负载均衡 · 反向代理 · WebSocket支持              │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│              业务逻辑层 (FastAPI Backend)                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ 用户认证  │  │ 智能对话  │  │ 知识管理  │              │
│  └──────────┘  └──────────┘  └──────────┘              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ RAG引擎  │  │GraphRAG  │  │ LLM服务  │              │
│  └──────────┘  └──────────┘  └──────────┘              │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│                   数据存储层 (Storage)                    │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐ │
│  │PostgreSQL│  │  Neo4j   │  │ ChromaDB │  │ Redis  │ │
│  │  关系数据  │  │  图数据库  │  │ 向量数据库 │  │  缓存   │ │
│  └──────────┘  └──────────┘  └──────────┘  └────────┘ │
└─────────────────────────────────────────────────────────┘
```

### 技术栈

#### 前端
- **框架**: React 18.2.0
- **语言**: TypeScript 5.3.3
- **UI库**: Ant Design 5.12.0
- **路由**: React Router v6.20.1
- **HTTP**: Axios 1.6.2
- **实时通信**: Socket.io-client
- **Markdown**: react-markdown

#### 后端
- **框架**: FastAPI 0.109.0
- **语言**: Python 3.12
- **LLM**: OpenAI API (GPT-4/GPT-3.5)
- **RAG框架**: LangChain 0.1.0
- **向量库**: ChromaDB 0.4.22
- **图数据库**: Neo4j 5.15
- **关系数据库**: PostgreSQL 15
- **缓存**: Redis 7.2
- **ORM**: SQLAlchemy 2.0.25

#### 部署
- **容器化**: Docker & Docker Compose
- **反向代理**: Nginx 1.25
- **任务队列**: Celery (可选)

---

## 🚀 快速开始

### 环境要求

- Docker 20.10+
- Docker Compose 2.0+
- Node.js 18+ (本地开发)
- Python 3.12+ (本地开发)

### 一键启动 (Docker)

1. **克隆项目**
```bash
git clone https://github.com/yourusername/intelligent-customer-service.git
cd intelligent-customer-service
```

2. **配置环境变量**
```bash
cp .env.example .env
```

编辑 `.env` 文件，设置必要的配置：
```env
# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here

# 数据库配置
POSTGRES_USER=admin
POSTGRES_PASSWORD=admin123
POSTGRES_DB=intelligent_cs

# Neo4j配置
NEO4J_AUTH=neo4j/password123

# Redis配置
REDIS_PASSWORD=redis_password
```

3. **启动服务**
```bash
cd docker
docker-compose up -d
```

4. **访问应用**
- 前端界面: http://localhost
- API文档: http://localhost/api/docs
- Neo4j浏览器: http://localhost:7474
- 数据库管理: http://localhost:5050 (Adminer)

### 本地开发

#### 后端开发

1. **安装依赖**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件
```

3. **启动数据库**
```bash
cd ../docker
docker-compose up postgres neo4j redis -d
cd ../backend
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
```
http://localhost:3000
```

---

## 📚 API文档

### 认证相关

#### 用户注册
```http
POST /api/auth/register
Content-Type: application/json

{
  "username": "testuser",
  "email": "test@example.com",
  "password": "password123"
}
```

#### 用户登录
```http
POST /api/auth/login
Content-Type: application/x-www-form-urlencoded

username=testuser&password=password123
```

#### 获取当前用户
```http
GET /api/auth/me
Authorization: Bearer {token}
```

### 对话相关

#### 创建对话
```http
POST /api/chat/conversations
Authorization: Bearer {token}
```

#### 发送消息
```http
POST /api/chat/conversations/{conversation_id}/message
Authorization: Bearer {token}
Content-Type: application/json

{
  "message": "你好，请问如何使用这个系统？",
  "use_rag": true,
  "knowledge_base_id": 1
}
```

#### 获取对话列表
```http
GET /api/chat/conversations?page=1&page_size=20
Authorization: Bearer {token}
```

### 知识库相关

#### 创建知识库
```http
POST /api/knowledge/bases
Authorization: Bearer {token}
Content-Type: application/json

{
  "name": "产品文档",
  "description": "公司产品相关文档",
  "chunk_size": 1000,
  "chunk_overlap": 200,
  "enable_graph": true
}
```

#### 上传文档
```http
POST /api/knowledge/bases/{kb_id}/upload
Authorization: Bearer {token}
Content-Type: multipart/form-data

file: document.pdf
```

#### 搜索知识
```http
POST /api/knowledge/bases/{kb_id}/search
Authorization: Bearer {token}
Content-Type: application/json

{
  "query": "产品价格",
  "top_k": 5,
  "search_type": "hybrid"
}
```

### 更多API文档
启动服务后访问: http://localhost:8000/api/docs

---

## 🧪 测试

### 运行所有测试
```bash
cd backend
pytest
```

### 运行特定测试
```bash
# 单元测试
pytest tests/ -m unit

# 集成测试
pytest tests/ -m integration

# RAG相关测试
pytest tests/ -m rag

# 生成覆盖率报告
pytest --cov=app --cov-report=html
```

### 前端测试
```bash
cd frontend
npm test
```

---

## 📦 项目结构

```
intelligent-customer-service/
├── backend/                 # 后端服务
│   ├── app/
│   │   ├── api/            # API路由
│   │   │   ├── auth.py     # 认证接口
│   │   │   ├── chat.py     # 对话接口
│   │   │   └── knowledge.py # 知识库接口
│   │   ├── core/           # 核心配置
│   │   │   ├── config.py   # 配置管理
│   │   │   └── database.py # 数据库连接
│   │   ├── models/         # 数据模型
│   │   │   ├── user.py
│   │   │   ├── conversation.py
│   │   │   └── knowledge_base.py
│   │   ├── services/       # 业务逻辑
│   │   │   ├── rag/        # RAG引擎
│   │   │   │   └── rag_engine.py
│   │   │   ├── graphrag/   # GraphRAG引擎
│   │   │   │   └── graph_engine.py
│   │   │   └── llm/        # LLM服务
│   │   │       └── llm_service.py
│   │   └── main.py         # 应用入口
│   ├── tests/              # 测试文件
│   │   ├── test_auth.py
│   │   ├── test_chat.py
│   │   └── test_knowledge.py
│   ├── requirements.txt    # Python依赖
│   ├── Dockerfile          # Docker镜像
│   └── pytest.ini          # 测试配置
│
├── frontend/               # 前端应用
│   ├── public/
│   │   └── index.html      # HTML模板
│   ├── src/
│   │   ├── components/     # React组件
│   │   │   ├── LoginPage.tsx
│   │   │   ├── ChatInterface.tsx
│   │   │   └── KnowledgeBase.tsx
│   │   ├── utils/
│   │   │   └── api.ts      # API封装
│   │   ├── App.tsx         # 应用主组件
│   │   ├── index.tsx       # 入口文件
│   │   ├── index.css       # 全局样式
│   │   └── App.css         # 应用样式
│   ├── package.json        # Node依赖
│   ├── Dockerfile          # Docker镜像
│   └── nginx.conf          # Nginx配置
│
├── docker/                 # Docker配置
│   ├── docker-compose.yml  # 服务编排
│   └── nginx.conf          # 网关配置
│
├── docs/                   # 项目文档
│   ├── API.md              # API文档
│   ├── ARCHITECTURE.md     # 架构设计
│   └── DEPLOYMENT.md       # 部署指南
│
├── plan.md                 # 项目规划
├── README.md               # 项目说明
└── .env.example            # 环境变量模板
```

---

## 🔧 配置说明

### RAG配置
```python
# backend/app/core/config.py

# 文本分块配置
CHUNK_SIZE = 1000              # 分块大小
CHUNK_OVERLAP = 200            # 分块重叠

# 向量检索配置
VECTOR_STORE_TYPE = 'chroma'    # chroma 或 faiss
EMBEDDING_MODEL = 'text-embedding-ada-002'

# 检索策略
DEFAULT_TOP_K = 5              # 默认检索数量
MMR_DIVERSITY = 0.5            # MMR多样性参数
ENSEMBLE_WEIGHTS = [0.5, 0.5]  # 混合检索权重
```

### GraphRAG配置
```python
# 图谱提取配置
ENTITY_EXTRACTION_MODEL = 'gpt-4'
RELATIONSHIP_EXTRACTION_MODEL = 'gpt-4'
MAX_GRAPH_DEPTH = 2            # 图谱遍历深度
```

### LLM配置
```python
# OpenAI配置
OPENAI_API_KEY = 'your-api-key'
LLM_MODEL = 'gpt-4'
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 2000
```

---

## 📊 性能优化

### 缓存策略
- Redis 缓存热点数据
- 向量索引持久化
- 图谱查询结果缓存

### 并发处理
- FastAPI 异步请求处理
- 数据库连接池
- Celery 异步任务队列 (可选)

### 存储优化
- 文档分块索引
- 向量压缩存储
- 图谱增量更新

---

## 🔒 安全特性

- JWT 认证授权
- 密码 BCrypt 加密
- SQL注入防护 (SQLAlchemy ORM)
- XSS 防护 (React转义)
- CORS 跨域配置
- API 限流保护
- 文件上传验证

---

## 🚀 部署指南

### 生产环境部署

1. **准备服务器**
```bash
# 安装 Docker 和 Docker Compose
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh
```

2. **配置域名和SSL**
```bash
# 编辑 nginx.conf
server {
    server_name your-domain.com;
    
    # SSL配置
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
}
```

3. **启动服务**
```bash
cd docker
docker-compose -f docker-compose.prod.yml up -d
```

4. **监控日志**
```bash
docker-compose logs -f
```

### 扩展部署
- 使用 Kubernetes 进行容器编排
- 配置负载均衡器 (Nginx/HAProxy)
- 设置监控告警 (Prometheus + Grafana)
- 配置日志收集 (ELK Stack)

---

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出建议！

1. Fork 项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

---

## 📝 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

---

## 👥 作者

- **您的名字** - *初始工作* - [YourGitHub](https://github.com/yourusername)

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Python Web 框架
- [LangChain](https://langchain.com/) - 强大的 LLM 应用开发框架
- [Ant Design](https://ant.design/) - 优秀的企业级 UI 设计语言
- [OpenAI](https://openai.com/) - 领先的 AI 模型提供商
- [Neo4j](https://neo4j.com/) - 世界领先的图数据库

---

## 📧 联系方式

- 项目主页: [https://github.com/yourusername/intelligent-customer-service](https://github.com/yourusername/intelligent-customer-service)
- 问题反馈: [Issues](https://github.com/yourusername/intelligent-customer-service/issues)
- 邮箱: your.email@example.com

---

<div align="center">

**⭐ 如果这个项目对您有帮助，请给个 Star！⭐**

Made with ❤️ by Intelligent Customer Service Team

</div>

