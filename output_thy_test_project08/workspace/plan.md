# 智能客服项目 - 全栈实现计划

## 项目概述
开发一个基于RAG和GraphRAG的智能客服系统，包含完整的全栈实现和Docker部署方案。

## 技术栈

### 前端
- React 18 + TypeScript
- TailwindCSS (UI样式)
- Ant Design (UI组件库)
- Axios (HTTP客户端)
- React Router (路由管理)

### 后端
- Python 3.12
- FastAPI (Web框架)
- LangChain (LLM编排)
- LlamaIndex (RAG框架)
- Neo4j (图数据库 - GraphRAG)
- PostgreSQL (关系型数据库)
- Redis (缓存)
- Celery (异步任务队列)

### RAG & GraphRAG
- 向量数据库: ChromaDB
- 图数据库: Neo4j
- LLM: 支持OpenAI/Ollama
- 知识图谱构建
- 混合检索策略

### DevOps
- Docker & Docker Compose
- Nginx (反向代理)
- pytest (测试框架)

## 项目结构

```
smart-customer-service/
├── frontend/                # 前端项目
│   ├── src/
│   │   ├── components/     # React组件
│   │   ├── pages/          # 页面组件
│   │   ├── services/       # API服务
│   │   ├── hooks/          # 自定义Hooks
│   │   └── utils/          # 工具函数
│   ├── public/
│   └── package.json
│
├── backend/                 # 后端项目
│   ├── app/
│   │   ├── api/            # API路由
│   │   ├── core/           # 核心配置
│   │   ├── models/         # 数据模型
│   │   ├── services/       # 业务逻辑
│   │   │   ├── rag/        # RAG服务
│   │   │   └── graphrag/   # GraphRAG服务
│   │   ├── db/             # 数据库操作
│   │   └── utils/          # 工具函数
│   ├── tests/              # 测试文件
│   ├── requirements.txt
│   └── Dockerfile
│
├── docker/                  # Docker配置
│   ├── docker-compose.yml
│   ├── nginx.conf
│   └── init-scripts/
│
├── docs/                    # 文档
│   ├── API.md
│   ├── ARCHITECTURE.md
│   └── DEPLOYMENT.md
│
└── README.md
```

## 核心功能模块

### 1. 用户管理
- 用户注册/登录
- 会话管理
- 历史记录

### 2. 智能问答
- RAG检索增强生成
- GraphRAG知识图谱查询
- 混合检索策略
- 上下文理解

### 3. 知识库管理
- 文档上传
- 知识点管理
- 向量化处理
- 图谱构建

### 4. 后台管理
- 用户管理
- 对话记录
- 知识库维护
- 系统配置

### 5. 数据分析
- 对话统计
- 热点问题分析
- 用户满意度分析

## 实施步骤

### Phase 1: 项目初始化 (当前阶段)
- [ ] 创建项目目录结构
- [ ] 配置开发环境
- [ ] 初始化前端项目
- [ ] 初始化后端项目

### Phase 2: 后端核心功能
- [ ] 实现RAG服务
- [ ] 实现GraphRAG服务
- [ ] 实现API接口
- [ ] 配置数据库

### Phase 3: 前端界面开发
- [ ] 实现聊天界面
- [ ] 实现管理后台
- [ ] 实现响应式设计

### Phase 4: Docker部署
- [ ] 编写Dockerfile
- [ ] 配置docker-compose
- [ ] 设置Nginx

### Phase 5: 测试与优化
- [ ] 单元测试
- [ ] 集成测试
- [ ] 性能优化

## 当前进度
- 正在创建项目基础结构...

