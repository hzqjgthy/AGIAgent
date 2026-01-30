# 智能客服系统项目规划

## 项目概述
构建一个基于RAG和GraphRAG的智能客服系统，全栈开发，Docker容器化部署

## 技术栈

### 前端
- React 18 + TypeScript
- Ant Design (UI组件库)
- Axios (HTTP客户端)
- React Router (路由管理)
- Socket.io-client (实时通信)

### 后端
- FastAPI (Python异步框架)
- LangChain (LLM应用框架)
- Neo4j (图数据库)
- ChromaDB (向量数据库)
- OpenAI API / 本地LLM

### 容器化
- Docker Compose
- 多容器部署

## 系统架构

### 核心模块
1. **用户界面层**：美观的聊天界面、管理后台
2. **API网关层**：RESTful API、WebSocket连接
3. **业务逻辑层**：

   - RAG引擎（向量检索）
   - GraphRAG引擎（知识图谱检索）
   - 对话管理器
   - 上下文管理
4. **数据层**：

   - Neo4j（知识图谱）
   - ChromaDB（向量存储）
   - PostgreSQL（用户数据、对话历史）
5. **ML/AI层**：

   - 文档嵌入
   - LLM推理
   - 知识抽取

## 实施计划

### Phase 1: 项目初始化 ✓
- 创建项目结构
- 配置Docker环境
- 设置依赖管理

### Phase 2: 后端核心功能
- FastAPI基础框架
- 数据库连接和模型
- RAG实现
- GraphRAG实现

### Phase 3: 前端界面
- 聊天界面
- 管理后台
- 响应式设计

### Phase 4: 集成与测试
- 系统集成
- 单元测试
- 集成测试
- E2E测试

## 引用的技能
- 技能查询将在实施过程中进行

## 当前状态
- 正在进行：Phase 1 - 项目初始化

