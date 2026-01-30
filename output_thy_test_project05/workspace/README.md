# 🤖 智能客服系统 (Intelligent Customer Service System)

[![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.2.0-blue?logo=react)](https://react.dev)
[![Python](https://img.shields.io/badge/Python-3.11+-yellow?logo=python)](https://www.python.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)](https://www.docker.com)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

一个基于 **RAG（检索增强生成）** 和 **GraphRAG（知识图谱增强生成）** 的企业级智能客服系统，采用前后端分离架构，支持多模态文档处理、实时对话、数据分析和可视化。

## ✨ 核心特性

### 🎯 智能对话
- **混合检索引擎**：结合向量检索（RAG）和知识图谱检索（GraphRAG）
- **上下文理解**：支持多轮对话和上下文记忆
- **多模态处理**：支持PDF、Word、TXT、Markdown等文档格式
- **实时响应**：基于WebSocket的实时消息推送
- **意图识别**：自动识别用户意图并分类

### 📚 知识管理
- **文档自动索引**：上传文档自动分块、向量化并索引
- **知识图谱构建**：从文档中自动提取实体和关系
- **图谱可视化**：交互式知识图谱展示和查询
- **版本管理**：支持文档版本控制和历史追踪

### 📊 数据分析
- **实时仪表板**：关键指标可视化展示
- **对话趋势分析**：多维度数据统计和趋势预测
- **用户满意度分析**：评分统计和情感分析
- **性能监控**：系统健康状态和响应时间监控

### 🎨 现代化UI
- **玻璃拟态设计**：采用Glassmorphism设计风格
- **响应式布局**：完美适配桌面、平板和移动设备
- **深色模式**：支持浅色/深色主题切换
- **流畅动画**：丝滑的页面过渡和交互效果

## 🏗️ 技术架构

### 前端技术栈
```
React 18.2.0
├── TypeScript 5.3.0
├── Vite 5.0.0
├── Ant Design 5.12.0
├── TailwindCSS 3.4.0
├── React Router 6.21.0
├── Zustand 4.4.0 (状态管理)
├── Recharts 2.10.0 (数据可视化)
└── React Markdown 9.0.0
```

### 后端技术栈
```
Python 3.11+
├── FastAPI 0.109.0
├── LangChain 0.1.0
├── OpenAI API 1.10.0
├── ChromaDB (向量数据库)
├── Neo4j (图数据库)
├── PostgreSQL (关系数据库)
├── Redis (缓存)
├── Celery (异步任务)
└── Loguru (日志)
```

### 基础设施
```
Docker & Docker Compose
├── Nginx (反向代理)
├── Qdrant (向量搜索引擎)
├── Neo4j (知识图谱数据库)
├── PostgreSQL (业务数据)
└── Redis (缓存和消息队列)
```

## 🚀 快速开始

### 环境要求
- Docker >= 20.10
- Docker Compose >= 2.0
- 8GB+ 内存
- 20GB+ 磁盘空间

### 一键启动

```bash
# 克隆项目
git clone https://github.com/your-repo/intelligent-customer-service.git
cd intelligent-customer-service

# 启动所有服务
./start.sh
```

启动后访问：
- 🌐 **前端界面**: http://localhost
- 🔧 **后端API**: http://localhost:8000
- 📚 **API文档**: http://localhost:8000/docs
- 🎯 **Neo4j控制台**: http://localhost:7474
- 🔍 **Qdrant控制台**: http://localhost:6333/dashboard

### 默认账号

| 角色 | 用户名 | 密码 | 权限 |
|------|--------|------|------|
| 管理员 | admin | admin123 | 全部权限 |
| 普通用户 | user | user123 | 读写权限 |

## 📖 使用指南

### 1️⃣ 智能对话

1. 登录系统后进入「智能对话」页面
2. 在输入框中输入您的问题
3. 系统会自动使用RAG和GraphRAG检索相关信息
4. 查看AI回复和相关文档来源

**高级功能**：
- 切换RAG/GraphRAG开关
- 查看对话历史
- 导出对话记录
- 实时查看AI思考过程

### 2️⃣ 文档管理

1. 进入「文档管理」页面
2. 点击「上传文档」按钮
3. 支持的格式：PDF、Word、TXT、Markdown
4. 系统自动处理并索引文档

**处理流程**：
```
文档上传 → 格式验证 → 内容提取 → 文本分块 → 向量化 → 索引存储
```

### 3️⃣ 知识图谱

1. 进入「知识图谱」页面
2. 查看自动构建的实体关系图
3. 手动添加实体和关系
4. 使用图谱查询功能

**图谱功能**：
- 自动实体提取
- 关系推理
- 路径查询
- 图谱可视化

### 4️⃣ 数据分析

1. 进入「数据分析」页面
2. 查看系统运行统计
3. 分析对话趋势
4. 生成数据报告

**分析维度**：
- 对话量趋势
- 用户满意度
- 意图分布
- 系统性能

## 🔧 配置说明

### 环境变量配置

编辑 `.env` 文件配置以下参数：

```bash
# OpenAI配置
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4-turbo-preview
OPENAI_EMBEDDING_MODEL=text-embedding-3-large

# 数据库配置
NEO4J_URI=bolt://neo4j:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=neo4j123

# RAG配置
CHUNK_SIZE=512
CHUNK_OVERLAP=50
TOP_K_RESULTS=5

# 文件上传配置
MAX_FILE_SIZE=10485760  # 10MB
```

## 🧪 测试

### 运行后端测试

```bash
# 进入后端目录
cd backend

# 运行所有测试
pytest tests/

# 运行特定测试
pytest tests/test_api.py

# 生成覆盖率报告
pytest --cov=app tests/
```

### 运行前端测试

```bash
# 进入前端目录
cd frontend

# 运行单元测试
npm test

# 运行E2E测试
npm run test:e2e
```

## 📁 项目结构

```
intelligent-customer-service/
├── frontend/                 # 前端React应用
│   ├── src/
│   │   ├── components/      # 通用组件
│   │   ├── pages/          # 页面组件
│   │   ├── services/       # API服务
│   │   ├── store/          # 状态管理
│   │   └── utils/          # 工具函数
│   ├── public/             # 静态资源
│   ├── Dockerfile
│   └── nginx.conf
│
├── backend/                # 后端FastAPI应用
│   ├── app/
│   │   ├── api/           # API路由
│   │   ├── core/          # 核心配置
│   │   ├── models/        # 数据模型
│   │   ├── services/      # 业务服务
│   │   │   ├── rag/       # RAG服务
│   │   │   └── graphrag/  # GraphRAG服务
│   │   └── utils/         # 工具函数
│   ├── tests/             # 测试代码
│   ├── main.py
│   └── Dockerfile
│
├── data/                   # 数据目录
│   ├── documents/         # 上传的文档
│   ├── chroma/            # 向量数据库
│   └── logs/              # 日志文件
│
├── docker-compose.yml      # Docker编排文件
├── .env.example           # 环境变量模板
├── start.sh               # 启动脚本
├── stop.sh                # 停止脚本
└── README.md              # 项目文档
```

## 🔒 安全说明

- 所有API接口都需要JWT认证
- 支持角色权限管理（RBAC）
- 文件上传大小限制
- SQL注入防护
- XSS攻击防护
- CORS配置

## 🚀 性能优化

- **前端优化**：
  - 代码分割和懒加载
  - 虚拟滚动
  - 图片压缩和CDN
  - 缓存策略

- **后端优化**：
  - 异步任务处理
  - 数据库连接池
  - Redis缓存
  - 查询优化

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 📞 联系方式

- 项目地址：https://github.com/your-repo/intelligent-customer-service
- 问题反馈：https://github.com/your-repo/intelligent-customer-service/issues
- 邮箱：your-email@example.com

---

**⭐ 如果这个项目对您有帮助，请给我们一个Star！**

