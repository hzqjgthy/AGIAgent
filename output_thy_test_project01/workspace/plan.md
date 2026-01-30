# 智能客服系统项目规划

## 项目概述
创建一个功能完整、界面美观的智能客服系统，集成RAG（检索增强生成）和GraphRAG技术，使用Docker容器化部署。

## 技术栈

### 前端
- React 18 + TypeScript
- TailwindCSS + shadcn/ui（美观的UI组件库）
- Vite（构建工具）
- Axios（HTTP客户端）

### 后端
- Python 3.11+
- FastAPI（高性能Web框架）
- LangChain（RAG框架）
- LlamaIndex（GraphRAG支持）
- Neo4j（图数据库）
- ChromaDB（向量数据库）
- OpenAI API / Ollama（LLM）

### 基础设施
- Docker & Docker Compose
- Nginx（反向代理）
- PostgreSQL（用户数据和对话历史）

## 核心功能模块

### 1. 知识库管理
- 文档上传和解析（PDF、TXT、Markdown）
- 文档向量化存储
- 知识图谱构建
- 知识库搜索和预览

### 2. RAG检索系统
- 向量相似度检索
- 混合检索（关键词+语义）
- 重排序算法
- 上下文优化

### 3. GraphRAG系统
- 实体抽取和关系构建
- 知识图谱可视化
- 图遍历查询
- 结构化上下文生成

### 4. 对话管理
- 多轮对话支持
- 会话历史管理
- 上下文保持
- 流式响应

### 5. 前端界面
- 现代化聊天界面
- 知识库管理面板
- 系统监控仪表盘
- 响应式设计

### 6. 用户系统
- 用户认证和授权
- 角色权限管理
- API密钥管理

## 项目结构

```
intelligent-customer-service/
├── frontend/              # 前端代码
│   ├── src/
│   │   ├── components/   # UI组件
│   │   ├── pages/        # 页面
│   │   ├── services/     # API服务
│   │   └── utils/        # 工具函数
│   ├── public/
│   └── package.json
├── backend/              # 后端代码
│   ├── app/
│   │   ├── api/          # API路由
│   │   ├── core/         # 核心配置
│   │   ├── models/       # 数据模型
│   │   ├── services/     # 业务逻辑
│   │   │   ├── rag/      # RAG服务
│   │   │   ├── graph/    # GraphRAG服务
│   │   │   └── llm/      # LLM服务
│   │   └── db/           # 数据库操作
│   ├── tests/            # 测试代码
│   └── requirements.txt
├── docker/               # Docker配置
│   ├── Dockerfile.frontend
│   ├── Dockerfile.backend
│   └── docker-compose.yml
└── docs/                 # 文档
```

## 实施步骤

### 阶段1：项目初始化（当前）
- 创建项目结构
- 配置开发环境
- 设置Docker基础架构

### 阶段2：后端核心开发
- 实现RAG检索系统
- 实现GraphRAG知识图谱
- 开发API接口
- 数据库集成

### 阶段3：前端开发
- 构建聊天界面
- 开发管理面板
- 集成API
- UI优化

### 阶段4：测试和部署
- 单元测试
- 集成测试
- Docker镜像构建
- 部署文档

## 当前进度
开始执行阶段1：项目初始化

