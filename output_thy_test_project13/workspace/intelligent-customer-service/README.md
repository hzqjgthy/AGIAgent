# 智能客服系统

<div align="center">

![RAG](https://img.shields.io/badge/RAG-Enabled-blue)
![GraphRAG](https://img.shields.io/badge/GraphRAG-Enabled-purple)
![React](https://img.shields.io/badge/React-18.2.0-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Latest-green)
![Docker](https://img.shields.io/badge/Docker-Ready-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

**基于 RAG 和 GraphRAG 的企业级智能客服系统**

</div>

---

## 📋 项目简介

智能客服系统是一个功能完整的企业级客户服务解决方案，集成了最新的检索增强生成（RAG）和图增强生成（GraphRAG）技术。系统能够准确理解用户查询，从知识库中检索相关信息，并提供高质量的智能回复。

### ✨ 核心特性

- 🔍 **智能检索 (RAG)**: 基于向量数据库的高精度语义检索
- 🕸️ **知识图谱 (GraphRAG)**: 利用实体关系进行多跳推理
- 💬 **智能对话**: 支持多轮对话和上下文理解
- 📚 **知识库管理**: 支持多种文档格式的上传和索引
- 🎫 **工单系统**: 完整的工单创建、分配、处理流程
- 📊 **数据分析**: 全面的系统监控和数据分析
- 🎨 **美观界面**: 基于 React + Ant Design 的现代化UI
- 🔐 **安全认证**: JWT 认证和基于角色的权限控制

---

## 🏗️ 技术栈

### 前端
- **框架**: React 18.2.0 + TypeScript
- **UI库**: Ant Design 5.12.0
- **样式**: Tailwind CSS 3.3.6
- **状态管理**: Zustand 4.4.7
- **路由**: React Router 6.20.0
- **构建工具**: Vite 5.0.8
- **HTTP客户端**: Axios 1.6.2

### 后端
- **框架**: FastAPI (Python 3.12)
- **ORM**: SQLAlchemy 2.0.23
- **认证**: JWT (python-jose)
- **向量数据库**: Milvus 2.3.3
- **图数据库**: Neo4j 5.15
- **关系数据库**: PostgreSQL 15
- **缓存**: Redis 7.0
- **LLM**: OpenAI API / LangChain

### 基础设施
- **容器化**: Docker + Docker Compose
- **反向代理**: Nginx
- **异步任务**: Celery (可选)

---

## 📁 项目结构

```
intelligent-customer-service/
├── frontend/                 # 前端项目
│   ├── src/
│   │   ├── components/      # 通用组件
│   │   ├── pages/          # 页面组件
│   │   ├── services/       # API服务
│   │   ├── store/          # 状态管理
│   │   ├── types/          # TypeScript类型定义
│   │   └── utils/          # 工具函数
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
│
├── backend/                 # 后端项目
│   ├── app/
│   │   ├── api/           # API路由
│   │   ├── core/          # 核心配置
│   │   ├── models/        # 数据模型
│   │   ├── rag/           # RAG引擎
│   │   ├── graphrag/      # GraphRAG引擎
│   │   ├── services/      # 业务逻辑
│   │   └── main.py        # 应用入口
│   ├── requirements.txt
│   ├── Dockerfile
│   └── start.sh
│
├── docker/                 # Docker配置
│   ├── docker-compose.yml
│   ├── nginx.conf
│   └── init-scripts/
│       └── init-db.sql
│
├── data/                   # 数据存储目录
│   ├── postgres/
│   ├── neo4j/
│   └── uploads/
│
└── docs/                   # 项目文档
    ├── API.md
    ├── DEPLOYMENT.md
    └── DEVELOPMENT.md
```

---

## 🚀 快速开始

### 方式一：Docker 部署（推荐）

1. **克隆项目**
```bash
git clone <repository-url>
cd intelligent-customer-service
```

2. **配置环境变量**
```bash
cp docker/.env.example docker/.env
# 编辑 docker/.env，配置数据库密码、API密钥等
```

3. **启动服务**
```bash
cd docker
docker-compose up -d
```

4. **访问应用**
- 前端: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs
- Neo4j浏览器: http://localhost:7474

### 方式二：本地开发

#### 1. 启动基础设施服务

```bash
cd docker
docker-compose up -d postgres neo4j milvus redis
```

#### 2. 启动后端

```bash
cd backend
./start.sh
# 或手动启动
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

#### 3. 启动前端

```bash
cd frontend
./start.sh
# 或手动启动
npm install
npm run dev
```

---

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
npm run test:e2e  # E2E测试
```

---

## 📖 使用说明

### 默认账号

系统初始化后，可以使用以下账号登录：

- **管理员**: admin / admin123
- **客服**: agent / agent123
- **普通用户**: user / user123

### 核心功能

#### 1. 知识库管理

- 支持创建多个知识库
- 支持上传 PDF、Word、TXT、Markdown 等格式文档
- 自动文档分块和向量化索引
- 支持知识库分类和标签管理

#### 2. 智能对话

- 基于RAG的语义检索
- 基于GraphRAG的知识推理
- 多轮对话支持
- 实时流式回复
- 引用来源展示

#### 3. 工单系统

- 工单创建和提交
- 工单自动/手动分配
- 工单状态跟踪
- 工单反馈和评分

#### 4. 数据分析

- 系统性能监控
- 用户行为分析
- 查询趋势统计
- 知识库使用分析

---

## 🔧 配置说明

### RAG 配置

- **Embedding模型**: OpenAI text-embedding-ada-002 / Sentence Transformers
- **向量数据库**: Milvus
- **分块大小**: 512 tokens
- **重叠大小**: 50 tokens
- **检索数量**: Top-K = 5

### GraphRAG 配置

- **图数据库**: Neo4j
- **最大跳数**: 3
- **实体抽取**: 基于NER
- **关系抽取**: 基于规则和LLM

---

## 📚 API 文档

完整的API文档请访问：http://localhost:8000/docs

主要API端点：

- `POST /api/auth/login` - 用户登录
- `POST /api/documents/upload` - 上传文档
- `POST /api/conversations/chat` - 智能对话
- `GET /api/rag/query` - RAG查询
- `GET /api/rag/graph/query` - 图谱查询
- `POST /api/tickets` - 创建工单

---

## 🛠️ 开发指南

### 添加新功能

1. **后端**: 在 `backend/app/api/` 中创建新的路由文件
2. **前端**: 在 `frontend/src/pages/` 中创建新的页面组件
3. **数据模型**: 在 `backend/app/models/` 中定义新模型
4. **API服务**: 在 `frontend/src/services/api.ts` 中添加API调用

### 代码规范

- **Python**: 遵循 PEP 8
- **TypeScript**: 遵循 ESLint 配置
- **Git**: 使用语义化提交信息

---

## 🐛 故障排除

### 常见问题

1. **数据库连接失败**
   - 检查 Docker 容器是否运行
   - 确认数据库配置正确

2. **向量检索无结果**
   - 确认文档已正确索引
   - 检查 Milvus 服务状态

3. **前端无法连接后端**
   - 检查 CORS 配置
   - 确认后端服务运行在 8000 端口

---

## 📄 许可证

MIT License

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

## 📞 联系方式

如有问题或建议，请通过以下方式联系：

- Email: support@example.com
- GitHub Issues: [项目Issues页面]

---

<div align="center">

**⭐ 如果这个项目对您有帮助，请给个星标！**

Made with ❤️ by Intelligent Customer Service Team

</div>

