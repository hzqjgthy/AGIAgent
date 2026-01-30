# 智能客服项目开发计划 (Smart Customer Service with RAG & GraphRAG)

## 项目概述
构建一个企业级智能客服系统，集成RAG（检索增强生成）和GraphRAG（图谱增强检索）技术，提供高质量的智能问答服务。

## 技术栈
### 前端

- React 18 + TypeScript
- TailwindCSS + shadcn/ui (现代美观UI)
- Vite (构建工具)
- Axios (HTTP客户端)

### 后端
- FastAPI (Python异步框架)
- LangChain (RAG框架)
- Neo4j (图数据库)
- ChromaDB (向量数据库)
- OpenAI API / 本地LLM

### 基础设施
- Docker + Docker Compose
- Nginx (反向代理)

## 核心功能模块

### 1. 文档管理模块
- 文档上传（PDF, DOCX, TXT, MD）
- 文档解析与分块
- 文档向量化
- 文档版本管理

### 2. 知识图谱模块
- 实体提取
- 关系抽取
- 知识图谱构建
- 图谱可视化

### 3. RAG检索模块
- 向量检索
- 图谱检索
- 混合检索策略
- 重排序算法

### 4. 对话管理模块
- 多轮对话
- 上下文管理
- 会话历史
- 流式输出

### 5. 前端界面
- 智能对话界面
- 管理后台
- 知识库管理
- 数据看板

## 项目结构
```
smart-customer-service/
├── frontend/                 # 前端代码
│   ├── src/
│   │   ├── components/      # React组件
│   │   ├── pages/           # 页面
│   │   ├── services/        # API服务
│   │   └── utils/           # 工具函数
│   ├── public/
│   └── package.json
├── backend/                  # 后端代码
│   ├── api/                 # API路由
│   ├── core/                # 核心逻辑
│   │   ├── rag/            # RAG模块
│   │   ├── graphrag/       # GraphRAG模块
│   │   └── llm/            # LLM调用
│   ├── models/             # 数据模型
│   ├── database/           # 数据库连接
│   └── main.py            # 应用入口
├── docker/                  # Docker配置
│   ├── Dockerfile.frontend
│   ├── Dockerfile.backend
│   └── docker-compose.yml
├── tests/                   # 测试代码
├── docs/                    # 文档
└── README.md
```

## 开发阶段

### Phase 1: 项目初始化 (当前阶段)
- 创建项目结构
- 配置开发环境
- 设置Docker环境

### Phase 2: 后端开发
- FastAPI框架搭建
- 数据库连接
- RAG核心功能
- GraphRAG实现
- API接口开发

### Phase 3: 前端开发
- React项目搭建
- UI组件开发
- 对话界面
- 管理后台

### Phase 4: 集成测试
- 单元测试
- 集成测试
- 性能测试

### Phase 5: Docker部署
- 容器化配置
- 编排部署
- 生产环境配置

## 当前状态
✅ 项目规划完成
🔄 开始创建项目结构...

