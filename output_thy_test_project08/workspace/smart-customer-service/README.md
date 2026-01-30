# 智能客服系统 (Smart Customer Service)

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12+-green.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/react-18+-blue.svg)](https://reactjs.org/)

> 基于 RAG 和 GraphRAG 技术的智能客服系统，提供精准的知识检索和自然语言对话能力

## 📋 项目简介

智能客服系统是一个全栈 AI 驱动的客户服务解决方案，整合了以下先进技术：

- **RAG (检索增强生成)**: 基于向量数据库的语义检索
- **GraphRAG**: 知识图谱增强的结构化推理
- **混合检索**: 结合关键词和语义搜索的高精度检索
- **智能对话**: 支持多轮对话上下文管理

### 核心特性

✨ **双模检索引擎**
- 向量语义检索 (ChromaDB)
- 知识图谱推理 (Neo4j)
- 混合检索重排序

🎨 **现代化前端界面**
- React 18 + TypeScript
- Ant Design 组件库
- 响应式设计
- 实时对话交互

🔧 **完整的后端架构**
- FastAPI 高性能框架
- 异步数据处理
- RESTful API 设计
- 完善的错误处理

📊 **数据可视化**
- 对话统计分析
- 知识库管理
- 图谱可视化
- 实时监控面板

## 🏗️ 技术架构

### 后端技术栈
```
FastAPI 0.104+
├── LangChain 0.1+         # LLM 编排框架
├── LlamaIndex 0.9+        # RAG 框架
├── PostgreSQL 15          # 主数据库
├── Redis 7                # 缓存数据库
├── Neo4j 5.15             # 图数据库
├── ChromaDB 0.4+          # 向量数据库
└── Celery + Flower        # 异步任务处理
```

### 前端技术栈
```
React 18
├── TypeScript             # 类型安全
├── Vite                   # 构建工具
├── Ant Design 5           # UI 组件库
├── React Router           # 路由管理
└── Axios                  # HTTP 客户端
```

### LLM 支持
- **本地模型**: Ollama (默认: qwen2)
- **云服务**: OpenAI GPT-3.5/4.0
- **灵活切换**: 配置文件一键切换

## 📁 项目结构

```
smart-customer-service/
├── backend/                # 后端服务
│   ├── app/
│   │   ├── api/           # API 路由
│   │   │   ├── chat.py    # 对话接口
│   │   │   └── knowledge.py # 知识库接口
│   │   ├── core/          # 核心配置
│   │   │   ├── config.py  # 配置管理
│   │   │   └── database.py # 数据库连接
│   │   ├── models/        # 数据模型
│   │   │   ├── user.py
│   │   │   ├── conversation.py
│   │   │   ├── knowledge.py
│   │   │   └── graph_entity.py
│   │   └── services/      # 业务服务
│   │       ├── rag/       # RAG 服务
│   │       │   └── base.py
│   │       └── graphrag/  # GraphRAG 服务
│   │           └── base.py
│   ├── tests/             # 测试文件
│   ├── main.py            # 应用入口
│   ├── requirements.txt   # Python 依赖
│   ├── Dockerfile         # Docker 配置
│   └── .env.example       # 环境变量示例
│
├── frontend/              # 前端应用
│   ├── src/
│   │   ├── components/    # 组件
│   │   │   └── Layout/
│   │   │       └── MainLayout.jsx
│   │   ├── pages/         # 页面
│   │   │   ├── ChatPage.jsx
│   │   │   ├── KnowledgePage.jsx
│   │   │   └── DashboardPage.jsx
│   │   ├── services/      # API 服务
│   │   │   ├── chatApi.js
│   │   │   └── knowledgeApi.js
│   │   ├── App.jsx        # 应用根组件
│   │   └── main.jsx       # 入口文件
│   ├── package.json       # Node 依赖
│   ├── vite.config.js     # Vite 配置
│   └── Dockerfile         # Docker 配置
│
├── docker/                # Docker 配置
│   └── docker-compose.yml
└── README.md              # 项目说明
```

## 🚀 快速开始

### 方式一: Docker 部署 (推荐)

1. **克隆项目**
```bash
git clone <repository-url>
cd smart-customer-service
```

2. **配置环境变量**
```bash
cp backend/.env.example backend/.env
# 编辑 backend/.env，配置数据库密码和 API 密钥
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

### 方式二: 本地开发

#### 后端启动

1. **安装依赖**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **启动依赖服务**
```bash
# 启动 PostgreSQL
docker run -d --name postgres -p 5432:5432 \
  -e POSTGRES_USER=smartcs \
  -e POSTGRES_PASSWORD=smartcs_pass \
  -e POSTGRES_DB=smart_customer_service \
  postgres:15-alpine

# 启动 Redis
docker run -d --name redis -p 6379:6379 redis:7-alpine

# 启动 Neo4j
docker run -d --name neo4j \
  -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/neo4j_pass \
  neo4j:5.15-community
```

3. **配置环境**
```bash
cp .env.example .env
# 编辑 .env 文件
```

4. **启动后端**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端启动

1. **安装依赖**
```bash
cd frontend
npm install
```

2. **启动开发服务器**
```bash
npm run dev
```

3. **访问应用**
打开浏览器访问 http://localhost:5173

## 🔧 配置说明

### 环境变量配置

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `DATABASE_URL` | PostgreSQL 连接字符串 | - |
| `REDIS_URL` | Redis 连接字符串 | - |
| `NEO4J_URI` | Neo4j 连接地址 | bolt://localhost:7687 |
| `USE_OLLAMA` | 是否使用本地 Ollama | true |
| `OLLAMA_BASE_URL` | Ollama 服务地址 | http://localhost:11434 |
| `OLLAMA_MODEL` | Ollama 模型名称 | qwen2 |
| `OPENAI_API_KEY` | OpenAI API 密钥 | - |
| `CHUNK_SIZE` | 文档分块大小 | 512 |
| `TOP_K` | 检索返回数量 | 5 |

### LLM 切换

**使用 Ollama (本地免费)**
```bash
# .env 文件
USE_OLLAMA=true
OLLAMA_MODEL=qwen2  # 或其他已下载的模型
```

**使用 OpenAI (付费)**
```bash
# .env 文件
USE_OLLAMA=false
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-3.5-turbo
```

## 📖 使用指南

### 1. 智能对话

1. 访问 http://localhost:3000
2. 在对话页面输入问题
3. 系统会自动从知识库检索相关信息
4. 支持开启"知识图谱增强"获得更精准的回答

### 2. 知识库管理

1. 进入"知识库管理"页面
2. 点击"上传文档"
3. 支持的格式: PDF, TXT, MD, DOCX
4. 系统会自动:

   - 解析文档内容
   - 创建向量索引
   - 构建知识图谱

### 3. 数据统计

1. 查看"数据统计"页面
2. 实时监控:

   - 对话数量
   - 知识库状态
   - 图谱统计
   - 系统健康状态

## 🧪 测试

### 后端测试

```bash
cd backend
pytest tests/ -v --cov=app --cov-report=html
```

### 前端测试

```bash
cd frontend
npm test
```

## 🎯 核心功能说明

### RAG 检索流程

```
用户查询
    ↓
文档切分 (SentenceSplitter)
    ↓
向量化 (Embedding)
    ↓
向量检索 (ChromaDB)
    ↓
Top-K 结果
    ↓
LLM 生成答案
```

### GraphRAG 增强流程

```
用户查询
    ↓
实体识别 (Entity Extraction)
    ↓
图谱检索 (Neo4j)
    ↓
子图提取 (Subgraph)
    ↓
上下文增强
    ↓
RAG 生成最终答案
```

### 混合检索

- **向量检索**: 语义相似度匹配
- **关键词检索**: 精确词匹配
- **重排序**: Reciprocal Rank Fusion (RRF)

## 📊 性能优化

- **异步处理**: FastAPI 异步路由
- **缓存策略**: Redis 会话缓存
- **数据库索引**: PostgreSQL 索引优化
- **向量压缩**: ChromaDB 持久化存储
- **批量操作**: 文档批量处理

## 🔐 安全特性

- **CORS 配置**: 跨域请求控制
- **输入验证**: Pydantic 数据校验
- **SQL 注入防护**: ORM 参数化查询
- **XSS 防护**: 前端输入转义
- **文件类型限制**: 上传文件白名单

## 🐛 常见问题

### 1. Ollama 连接失败

**问题**: 后端无法连接 Ollama

**解决**:
```bash
# 检查 Ollama 是否运行
ollama list

# 拉取模型
ollama pull qwen2

# 检查端口
curl http://localhost:11434/api/tags
```

### 2. Neo4j 连接超时

**问题**: 图数据库连接失败

**解决**:
```bash
# 检查 Neo4j 容器状态
docker ps | grep neo4j

# 查看日志
docker logs neo4j

# 重启容器
docker restart neo4j
```

### 3. 前端代理错误

**问题**: API 请求 404

**解决**:
- 检查 `vite.config.js` 代理配置
- 确认后端服务已启动
- 查看浏览器控制台网络请求

## 🤝 贡献指南

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📝 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 📮 联系方式

- 项目地址: [GitHub Repository]
- 问题反馈: [Issues]
- 邮箱: your-email@example.com

## 🌟 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的 Python Web 框架
- [LlamaIndex](https://www.llamaindex.ai/) - 强大的 RAG 框架
- [Ant Design](https://ant.design/) - 优秀的 React UI 组件库
- [Neo4j](https://neo4j.com/) - 领先的图数据库

---

⭐ 如果这个项目对你有帮助，请给它一个 Star！

