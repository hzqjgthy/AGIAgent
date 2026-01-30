# 智能客服系统项目计划

## 项目概述
构建一个功能完整的前后端分离智能客服系统，集成RAG（检索增强生成）和GRAPHRAG（知识图谱增强检索）技术。

## 技术栈

### 前端
- React 18 + TypeScript
- Ant Design UI组件库
- Axios HTTP客户端
- React Router路由
- WebSocket实时通信

### 后端
- Python 3.12
- FastAPI Web框架
- SQLAlchemy ORM
- PostgreSQL数据库
- Redis缓存
- Celery异步任务队列

### AI/ML组件
- OpenAI GPT API / 本地LLM
- LangChain框架
- Chroma向量数据库
- Neo4j图数据库（GRAPHRAG）
- Sentence Transformers嵌入模型

### 部署
- Docker & Docker Compose
- Nginx反向代理

## 项目结构

```
intelligent-customer-service/
├── frontend/                # 前端React应用
│   ├── src/
│   │   ├── components/     # React组件
│   │   ├── pages/         # 页面
│   │   ├── services/      # API服务
│   │   ├── hooks/         # 自定义Hooks
│   │   └── utils/         # 工具函数
│   ├── package.json
│   └── Dockerfile
│
├── backend/                # 后端FastAPI应用
│   ├── app/
│   │   ├── api/           # API路由
│   │   ├── core/          # 核心配置
│   │   ├── models/        # 数据模型
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # 业务逻辑
│   │   │   ├── rag/       # RAG服务
│   │   │   ├── graphrag/  # GRAPHRAG服务
│   │   │   └── llm/       # LLM服务
│   │   └── db/            # 数据库操作
│   ├── tests/             # 测试文件
│   ├── requirements.txt
│   └── Dockerfile
│
├── docker-compose.yml     # Docker编排
├── .env.example          # 环境变量示例
└── README.md             # 项目文档
```

## 核心功能模块

### 1. 用户管理
- 用户注册/登录
- 用户信息管理
- 会话历史记录

### 2. 智能对话
- 实时聊天界面
- 多轮对话管理
- 上下文理解

### 3. RAG系统
- 文档上传与处理
- 文本分块与向量化
- 相似度检索
- 答案生成

### 4. GRAPHRAG系统
- 知识图谱构建
- 实体关系提取
- 图谱检索
- 知识推理

### 5. 管理后台
- 知识库管理
- 对话记录查看
- 系统配置
- 数据分析

## 实施步骤

### Phase 1: 项目初始化
- [x] 创建项目计划
- [ ] 设置Docker环境
- [ ] 初始化前后端项目结构

### Phase 2: 后端开发
- [ ] FastAPI基础框架
- [ ] 数据库模型设计
- [ ] 用户认证API
- [ ] RAG服务实现
- [ ] GRAPHRAG服务实现
- [ ] WebSocket实时通信

### Phase 3: 前端开发
- [ ] React应用搭建
- [ ] UI组件开发
- [ ] 聊天界面
- [ ] 管理后台
- [ ] API集成

### Phase 4: 测试
- [ ] 单元测试
- [ ] 集成测试
- [ ] E2E测试
- [ ] 性能测试

### Phase 5: 部署
- [ ] Docker镜像构建
- [ ] Docker Compose配置
- [ ] 生产环境部署

## 当前状态
正在进行 Phase 1: 项目初始化

