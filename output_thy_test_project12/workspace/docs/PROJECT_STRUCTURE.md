# 📁 智能客服系统 - 项目目录结构

本文档详细说明了智能客服系统的完整目录结构和各文件的功能说明。

---

## 🌲 完整目录树

```
intelligent-customer-service/
├── backend/                          # 后端服务
│   ├── app/                          # 应用主目录
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI应用入口
│   │   │
│   │   ├── api/                      # API路由层
│   │   │   ├── __init__.py
│   │   │   ├── auth.py               # 用户认证接口
│   │   │   ├── chat.py               # 聊天对话接口
│   │   │   └── knowledge.py          # 知识库管理接口
│   │   │
│   │   ├── core/                     # 核心配置
│   │   │   ├── __init__.py
│   │   │   ├── config.py             # 配置管理
│   │   │   ├── database.py           # 数据库连接
│   │   │   └── security.py           # 安全相关（JWT等）
│   │   │
│   │   ├── models/                   # 数据模型（ORM）
│   │   │   ├── __init__.py
│   │   │   ├── user.py               # 用户模型
│   │   │   ├── conversation.py       # 对话和消息模型
│   │   │   └── knowledge_base.py     # 知识库相关模型
│   │   │
│   │   ├── schemas/                  # Pydantic模式
│   │   │   ├── __init__.py
│   │   │   ├── user.py               # 用户数据验证
│   │   │   ├── chat.py               # 聊天数据验证
│   │   │   └── knowledge.py          # 知识库数据验证
│   │   │
│   │   ├── services/                 # 业务逻辑层
│   │   │   ├── rag/                  # RAG引擎
│   │   │   │   ├── __init__.py
│   │   │   │   └── rag_engine.py     # RAG检索引擎
│   │   │   │
│   │   │   ├── graphrag/             # GraphRAG引擎
│   │   │   │   ├── __init__.py
│   │   │   │   └── graph_engine.py   # 知识图谱引擎
│   │   │   │
│   │   │   ├── llm/                  # LLM服务
│   │   │   │   ├── __init__.py
│   │   │   │   └── llm_service.py    # LLM交互服务
│   │   │   │
│   │   │   └── auth/                 # 认证服务
│   │   │       ├── __init__.py
│   │   │       └── auth_service.py   # 认证逻辑
│   │   │
│   │   ├── utils/                    # 工具函数
│   │   │   ├── __init__.py
│   │   │   ├── file_handler.py       # 文件处理
│   │   │   ├── text_processor.py     # 文本处理
│   │   │   └── logger.py             # 日志工具
│   │   │
│   │   └── middleware/               # 中间件
│   │       ├── __init__.py
│   │       ├── auth.py               # 认证中间件
│   │       └── rate_limit.py         # 限流中间件
│   │
│   ├── tests/                        # 测试文件
│   │   ├── __init__.py
│   │   ├── test_auth.py              # 认证测试
│   │   ├── test_chat.py              # 聊天测试
│   │   ├── test_knowledge.py         # 知识库测试
│   │   ├── test_rag.py               # RAG测试
│   │   └── test_graphrag.py          # GraphRAG测试
│   │
│   ├── logs/                         # 日志目录
│   │   ├── app.log                   # 应用日志
│   │   ├── error.log                 # 错误日志
│   │   └── access.log                # 访问日志
│   │
│   ├── uploads/                      # 上传文件目录
│   │   └── documents/                # 上传的文档
│   │
│   ├── chroma_db/                    # ChromaDB向量数据库
│   │   └── kb_*/                     # 各知识库的向量索引
│   │
│   ├── requirements.txt              # Python依赖
│   ├── Dockerfile                    # Docker镜像配置
│   ├── pytest.ini                    # Pytest测试配置
│   └── .env                          # 环境变量（不提交）
│
├── frontend/                         # 前端应用
│   ├── public/                       # 静态资源
│   │   ├── index.html                # HTML模板
│   │   ├── favicon.ico               # 网站图标
│   │   └── robots.txt                # 爬虫配置
│   │
│   ├── src/                          # 源代码
│   │   ├── components/               # React组件
│   │   │   ├── common/               # 通用组件
│   │   │   │   ├── Header.tsx        # 头部组件
│   │   │   │   ├── Footer.tsx        # 底部组件
│   │   │   │   ├── Loading.tsx       # 加载组件
│   │   │   │   └── ErrorBoundary.tsx # 错误边界
│   │   │   │
│   │   │   ├── auth/                 # 认证组件
│   │   │   │   ├── LoginPage.tsx     # 登录注册页
│   │   │   │   └── RegisterForm.tsx  # 注册表单
│   │   │   │
│   │   │   ├── chat/                 # 聊天组件
│   │   │   │   ├── ChatInterface.tsx # 聊天界面
│   │   │   │   ├── MessageList.tsx   # 消息列表
│   │   │   │   ├── MessageItem.tsx   # 消息项
│   │   │   │   ├── InputArea.tsx     # 输入区域
│   │   │   │   └── ConversationSidebar.tsx # 对话侧边栏
│   │   │   │
│   │   │   └── knowledge/            # 知识库组件
│   │   │       ├── KnowledgeBase.tsx # 知识库主页
│   │   │       ├── DocumentList.tsx  # 文档列表
│   │   │       ├── UploadModal.tsx   # 上传模态框
│   │   │       └── SearchPanel.tsx   # 搜索面板
│   │   │
│   │   ├── hooks/                    # 自定义Hooks
│   │   │   ├── useAuth.ts            # 认证Hook
│   │   │   ├── useChat.ts            # 聊天Hook
│   │   │   ├── useKnowledge.ts       # 知识库Hook
│   │   │   └── useDebounce.ts        # 防抖Hook
│   │   │
│   │   ├── utils/                    # 工具函数
│   │   │   ├── api.ts                # API封装
│   │   │   ├── request.ts            # 请求工具
│   │   │   ├── storage.ts            # 本地存储
│   │   │   └── format.ts             # 格式化工具
│   │   │
│   │   ├── contexts/                 # Context
│   │   │   ├── AuthContext.tsx       # 认证上下文
│   │   │   └── ThemeContext.tsx      # 主题上下文
│   │   │
│   │   ├── types/                    # TypeScript类型
│   │   │   ├── auth.ts               # 认证类型
│   │   │   ├── chat.ts               # 聊天类型
│   │   │   └── knowledge.ts          # 知识库类型
│   │   │
│   │   ├── App.tsx                   # 应用主组件
│   │   ├── App.css                   # 应用样式
│   │   ├── index.tsx                 # 应用入口
│   │   └── index.css                 # 全局样式
│   │
│   ├── package.json                  # Node依赖
│   ├── tsconfig.json                 # TypeScript配置
│   ├── vite.config.ts                # Vite配置
│   ├── Dockerfile                    # Docker镜像配置
│   └── nginx.conf                    # Nginx配置
│
├── docker/                           # Docker配置
│   ├── docker-compose.yml            # 开发环境编排
│   ├── docker-compose.prod.yml       # 生产环境编排
│   ├── nginx.conf                    # Nginx网关配置
│   ├── start.sh                      # 启动脚本
│   └── stop.sh                       # 停止脚本
│
├── data/                             # 数据持久化目录
│   ├── postgres/                     # PostgreSQL数据
│   ├── neo4j/                        # Neo4j数据
│   └── redis/                        # Redis数据
│
├── docs/                             # 项目文档
│   ├── ARCHITECTURE.md               # 架构设计文档
│   ├── DEPLOYMENT.md                 # 部署指南
│   ├── API.md                        # API文档
│   ├── PROJECT_STRUCTURE.md          # 项目结构说明（本文件）
│   └── DEVELOPMENT.md                # 开发指南
│
├── backups/                          # 备份目录
│   └── .gitkeep                      # 保持目录
│
├── scripts/                          # 脚本目录
│   ├── init_db.py                    # 数据库初始化
│   ├── seed_data.py                  # 种子数据
│   └── migrate.py                    # 数据迁移
│
├── plan.md                           # 项目规划
├── README.md                         # 项目说明
├── .env.example                      # 环境变量模板
├── .gitignore                        # Git忽略文件
└── docker-compose.yml                # 顶层Docker编排（可选）

```

---

## 📂 目录功能说明

### 1. 后端目录 (backend/)

#### app/main.py
- **功能**: FastAPI应用的主入口点
- **职责**: 
  - 创建FastAPI应用实例
  - 配置中间件（CORS、Gzip等）
  - 注册路由
  - 生命周期管理

#### app/api/
- **功能**: API路由层，处理HTTP请求
- **文件说明**:
  - `auth.py`: 用户注册、登录、登出
  - `chat.py`: 对话管理、消息发送、反馈提交
  - `knowledge.py`: 知识库CRUD、文档上传、搜索

#### app/core/
- **功能**: 核心配置和基础设施
- **文件说明**:
  - `config.py`: 使用Pydantic Settings管理配置
  - `database.py`: 数据库连接池管理
  - `security.py`: JWT、密码哈希等安全功能

#### app/models/
- **功能**: SQLAlchemy ORM模型
- **文件说明**:
  - `user.py`: 用户表结构
  - `conversation.py`: 对话和消息表
  - `knowledge_base.py`: 知识库、文档、分块表

#### app/services/
- **功能**: 业务逻辑层
- **子目录说明**:
  - `rag/`: RAG检索引擎实现
  - `graphrag/`: 知识图谱增强引擎
  - `llm/`: LLM交互服务
  - `auth/`: 认证业务逻辑

#### backend/tests/
- **功能**: 测试文件
- **测试类型**:
  - 单元测试（pytest）
  - 集成测试
  - API测试

### 2. 前端目录 (frontend/)

#### src/components/
- **功能**: React组件
- **分类**:
  - `common/`: 通用组件（Loading、Header等）
  - `auth/`: 认证相关页面
  - `chat/`: 聊天界面组件
  - `knowledge/`: 知识库管理组件

#### src/utils/
- **功能**: 工具函数和API封装
- **文件说明**:
  - `api.ts`: 封装所有API调用
  - `request.ts`: Axios实例配置
  - `storage.ts`: LocalStorage封装

#### src/hooks/
- **功能**: 自定义React Hooks
- **示例**:
  - `useAuth`: 认证状态管理
  - `useChat`: 聊天功能封装
  - `useKnowledge`: 知识库操作封装

### 3. Docker目录 (docker/)

#### docker-compose.yml
- **功能**: 定义开发环境的服务编排
- **服务**:
  - postgres: PostgreSQL数据库
  - neo4j: Neo4j图数据库
  - redis: Redis缓存
  - backend: FastAPI后端
  - frontend: React前端
  - nginx: 反向代理

#### start.sh / stop.sh
- **功能**: 自动化部署脚本
- **特性**:
  - 环境检查
  - 服务启动/停止
  - 健康检查
  - 日志查看

### 4. 文档目录 (docs/)

#### ARCHITECTURE.md
- 系统架构设计
- 技术选型说明
- 数据流程图

#### DEPLOYMENT.md
- 部署步骤
- 配置说明
- 故障排查

#### API.md
- API接口文档
- 请求/响应示例
- 错误码说明

---

## 🔄 数据流向

```
用户请求
    ↓
Nginx (反向代理)
    ↓
┌─────────────┬─────────────┬─────────────┐
│  前端        │  后端API     │  服务层      │
│  (React)    │  (FastAPI)  │  (Services) │
└─────────────┴─────────────┴─────────────┘
                                      ↓
    ┌─────────────────────────────────┐
    │              数据层              │
    │  PostgreSQL | Neo4j | ChromaDB  │
    └─────────────────────────────────┘
```

---

## 📝 文件命名规范

### Python文件
- 使用小写字母和下划线：`user_service.py`
- 测试文件以`test_`开头：`test_auth.py`

### TypeScript/React文件
- 组件使用PascalCase：`ChatInterface.tsx`
- 工具文件使用camelCase：`api.ts`
- Hooks使用`use`前缀：`useAuth.ts`

### 配置文件
- 使用小写：`package.json`
- 点分隔：`.env.example`

---

## 🎯 最佳实践

### 目录组织原则
1. **按功能分层**: API → Services → Models
2. **职责单一**: 每个模块只负责一个功能
3. **依赖注入**: 使用FastAPI的依赖注入系统
4. **类型安全**: 使用Pydantic和TypeScript确保类型安全

### 文件管理原则
1. **小而专**: 单个文件不超过500行
2. **清晰命名**: 文件名应清楚表达其功能
3. **模块化**: 相关功能放在同一目录
4. **易于测试**: 结构便于编写测试

---

## 🚀 扩展指南

### 添加新API端点
1. 在`backend/app/api/`创建新文件
2. 在`backend/app/main.py`注册路由
3. 在`frontend/src/utils/api.ts`添加API调用
4. 创建对应的React组件
5. 编写测试

### 添加新服务
1. 在`backend/app/services/`创建新目录
2. 实现服务逻辑
3. 在API层调用服务
4. 更新依赖注入
5. 编写单元测试

### 添加新数据模型
1. 在`backend/app/models/`创建模型文件
2. 创建对应的Pydantic Schema
3. 编写数据库迁移
4. 更新API接口
5. 更新前端类型定义

---

## 📊 统计信息

- **后端代码文件**: ~30个
- **前端组件文件**: ~20个
- **测试文件**: ~10个
- **配置文件**: ~15个
- **文档文件**: ~5个

**总计**: ~80个核心文件

---

**最后更新**: 2025-01-23  
**维护者**: Intelligent Customer Service Team

