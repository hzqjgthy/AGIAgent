# 🤖 智能客服系统 (Smart Customer Service System)

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.12-green)
![FastAPI](https://img.shields.io/badge/fastapi-0.104.1-red)
![Next.js](https://img.shields.io/badge/next.js-14.0.4-black)
![License](https://img.shields.io/badge/license-MIT-blue)

**基于RAG和GraphRAG技术的企业级智能客服系统**

</div>

---

## 📋 项目简介

智能客服系统是一个功能完整的全栈AI应用，采用先进的**RAG（检索增强生成）**和**GraphRAG（图增强检索生成）**技术，提供智能问答、文档管理、实时对话等功能。

### ✨ 核心特性

- 🔍 **混合检索引擎**：结合向量检索和知识图谱检索，提升回答准确性
- 🤖 **AI对话系统**：基于Llama3大语言模型的智能问答
- 📄 **文档管理**：支持PDF、DOCX、TXT等多种格式的文档上传和处理
- 💬 **实时通信**：WebSocket支持流式对话，提供更好的用户体验
- 🔐 **用户认证**：JWT身份验证和权限管理
- 📊 **知识图谱**：基于Neo4j构建实体关系网络
- 🎨 **美观界面**：现代化的Next.js前端设计
- 🐳 **容器化部署**：完整的Docker支持，一键部署

---

## 🏗️ 技术架构

### 后端技术栈

- **框架**: FastAPI 0.104.1
- **语言**: Python 3.12
- **数据库**:
  - PostgreSQL 15 (关系数据)
  - Neo4j 5.15 (图数据库)
  - ChromaDB (向量数据库)
  - Redis 7 (缓存)
- **AI引擎**: Ollama (Llama3)
- **NLP**: spaCy, LangChain
- **认证**: JWT (Passlib + PyJWT)

### 前端技术栈

- **框架**: Next.js 14.0.4 (React 18)
- **语言**: TypeScript
- **样式**: TailwindCSS
- **状态管理**: Zustand
- **UI组件**: Radix UI
- **Markdown**: ReactMarkdown

### DevOps

- **容器**: Docker & Docker Compose
- **反向代理**: Nginx (可选)

---

## 🚀 快速开始

### 环境要求

- Docker 20.10+
- Docker Compose 2.20+
- Node.js 20+ (本地开发)
- Python 3.12+ (本地开发)

### 1. 克隆项目

```bash
git clone https://github.com/yourusername/smart-customer-service.git
cd smart-customer-service
```

### 2. 配置环境变量

```bash
# 复制环境变量模板
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local
```

编辑 `backend/.env`:

```env
# 数据库配置
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/smart_customer_service

# Neo4j配置
NEO4J_URI=bolt://neo4j:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password123

# Redis配置
REDIS_URL=redis://redis:6379/0

# ChromaDB配置
CHROMADB_HOST=chromadb
CHROMADB_PORT=8000

# Ollama配置
OLLAMA_BASE_URL=http://ollama:11434
OLLAMA_MODEL=llama3

# JWT配置
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# 应用配置
ENVIRONMENT=development
DEBUG=true
GRAPHRAG_ENABLED=true
```

### 3. 使用Docker Compose启动

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f backend

# 拉取Llama3模型
docker-compose exec ollama ollama pull llama3
```

### 4. 访问应用

- **前端界面**: http://localhost:3000
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/api/docs
- **Neo4j浏览器**: http://localhost:7474
- **Ollama**: http://localhost:11434

### 5. 创建初始用户

```bash
# 注册管理员账户
curl -X POST http://localhost:8000/api/auth/register \
  -H 'Content-Type: application/json' \
  -d '{
    "username": "admin",
    "email": "admin@example.com",
    "password": "admin123"
  }'
```

---

## 📖 使用指南

### 用户认证

系统提供完整的用户认证功能：

1. **注册**: 创建新账户
2. **登录**: 获取JWT Token
3. **权限管理**: 支持普通用户和管理员角色

### 文档上传

支持多种文档格式的上传和处理：

```bash
# 上传文档
curl -X POST http://localhost:8000/api/documents/upload \
  -H 'Authorization: Bearer YOUR_TOKEN' \
  -F 'file=@document.pdf' \
  -F 'title=产品手册' \
  -F 'description=产品使用说明'
```

文档处理流程：
1. 文件上传到服务器
2. 提取文本内容
3. 文本分块
4. 向量化存储到ChromaDB
5. 提取实体构建知识图谱

### 智能问答

系统提供两种问答模式：

#### 1. REST API模式

```bash
curl -X POST http://localhost:8000/api/chat/query \
  -H 'Authorization: Bearer YOUR_TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{
    "query": "如何使用产品？",
    "use_graph": true,
    "conversation_id": null
  }'
```

#### 2. WebSocket流式模式

```javascript
const ws = new WebSocket('ws://localhost:8000/api/ws/chat?token=YOUR_TOKEN');

ws.onopen = () => {
  ws.send(JSON.stringify({
    type: 'chat',
    query: '如何使用产品？',
    use_graph: true
  }));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  if (data.type === 'chunk') {
    // 处理流式响应
    console.log(data.content);
  }
};
```

---

## 🧪 测试

### 后端测试

```bash
# 进入后端容器
docker-compose exec backend bash

# 运行单元测试
pytest tests/ -v

# 运行测试并生成覆盖率报告
pytest tests/ --cov=app --cov-report=html
```

### 前端测试

```bash
# 进入前端容器
docker-compose exec frontend bash

# 运行测试
npm test

# 运行测试并生成覆盖率报告
npm run test:coverage
```

### 集成测试

```bash
# 运行完整的集成测试套件
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

---

## 📁 项目结构

```
smart-customer-service/
├── backend/                 # 后端服务
│   ├── app/
│   │   ├── api/            # API路由
│   │   │   ├── auth.py     # 认证接口
│   │   │   ├── chat.py     # 聊天接口
│   │   │   ├── documents.py # 文档管理
│   │   │   └── websocket.py # WebSocket
│   │   ├── core/           # 核心配置
│   │   ├── db/             # 数据库
│   │   ├── models/         # 数据模型
│   │   ├── services/       # 业务逻辑
│   │   │   ├── graphrag/   # GraphRAG服务
│   │   │   ├── rag/        # RAG服务
│   │   │   ├── llm/        # LLM服务
│   │   │   └── websocket/  # WebSocket服务
│   │   └── main.py         # 应用入口
│   ├── tests/              # 测试文件
│   ├── requirements.txt    # Python依赖
│   └── Dockerfile
├── frontend/               # 前端应用
│   ├── src/
│   │   ├── app/           # 页面组件
│   │   ├── components/    # UI组件
│   │   ├── lib/           # 工具库
│   │   └── styles/        # 样式文件
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml      # Docker编排
└── README.md
```

---

## 🔧 配置说明

### GraphRAG配置

系统支持知识图谱增强检索，可通过环境变量配置：

```env
GRAPHRAG_ENABLED=true  # 启用GraphRAG
```

GraphRAG功能：
- 实体抽取：使用spaCy NER提取命名实体
- 关系构建：分析文档中实体间的关系
- 图检索：通过Neo4j遍历实体关系
- 结果增强：将图谱信息与向量检索融合

### LLM配置

支持多种LLM模型：

```env
OLLAMA_MODEL=llama3       # 使用Llama3
OLLAMA_MODEL=llama3:70b   # 使用Llama3 70B
OLLAMA_MODEL=mistral      # 使用Mistral
```

---

## 📊 API文档

完整的API文档请访问：http://localhost:8000/api/docs

### 主要API端点

| 端点 | 方法 | 描述 |
|------|------|------|
| `/api/auth/register` | POST | 用户注册 |
| `/api/auth/login` | POST | 用户登录 |
| `/api/documents/upload` | POST | 上传文档 |
| `/api/documents` | GET | 获取文档列表 |
| `/api/chat/query` | POST | 智能问答 |
| `/api/chat/conversations` | GET | 获取对话历史 |
| `/api/ws/chat` | WebSocket | 实时对话 |

---

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启Pull Request

---

## 📝 许可证

本项目采用MIT许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

---

## 👨‍💻 作者

智能客服系统开发团队

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的Python Web框架
- [Next.js](https://nextjs.org/) - React生产框架
- [LangChain](https://langchain.com/) - AI应用开发框架
- [Ollama](https://ollama.ai/) - 本地运行大语言模型
- [Neo4j](https://neo4j.com/) - 图数据库平台

---

## 📮 联系方式

- 问题反馈: [GitHub Issues](https://github.com/yourusername/smart-customer-service/issues)
- 邮箱: support@example.com

---

<div align="center">

**如果这个项目对您有帮助，请给一个⭐️**

Made with ❤️ by Smart Customer Service Team

</div>

