# 智能客服系统 - 项目计划

## 项目概述

### 项目目标
构建一个企业级全栈智能客服系统，集成RAG（检索增强生成）和GraphRAG（图谱增强生成）技术，提供智能对话、文档管理和知识图谱查询功能。

### 核心特性
- 🤖 基于RAG的智能问答系统
- 🧠 GraphRAG知识图谱推理
- 📄 多格式文档处理（PDF, TXT, MD, DOCX）
- 💬 多轮对话管理
- 🎨 现代化React前端界面
- 🐳 Docker容器化部署

## 技术架构

### 后端技术栈
- **框架**: FastAPI (Python 3.12)
- **LLM框架**: LangChain + LlamaIndex
- **向量数据库**: ChromaDB
- **图数据库**: Neo4j
- **关系数据库**: PostgreSQL
- **缓存**: Redis

### 前端技术栈
- **框架**: React 18 + TypeScript
- **UI库**: Ant Design 5
- **样式**: TailwindCSS
- **状态管理**: React Query
- **路由**: React Router

### DevOps
- **容器化**: Docker + Docker Compose
- **反向代理**: Nginx
- **CI/CD**: 准备就绪

## 项目结构

```
intelligent-cs-system/
├── backend/                 # 后端服务
│   ├── app/
│   │   ├── api/            # API路由层
│   │   │   ├── __init__.py
│   │   │   ├── chat.py     # 聊天API
│   │   │   └── documents.py # 文档API
│   │   ├── core/           # 核心配置
│   │   │   ├── __init__.py
│   │   │   └── config.py   # 配置管理
│   │   ├── models/         # 数据模型
│   │   │   ├── __init__.py
│   │   │   └── database.py # 数据库模型
│   │   ├── services/       # 业务逻辑层
│   │   │   ├── rag/        # RAG服务
│   │   │   │   ├── __init__.py
│   │   │   │   ├── rag_service.py      # RAG主服务
│   │   │   │   ├── vector_store.py     # 向量存储
│   │   │   │   ├── retriever.py        # 检索器
│   │   │   │   └── prompt_template.py  # 提示模板
│   │   │   ├── graphrag/    # GraphRAG服务
│   │   │   │   ├── __init__.py
│   │   │   │   ├── graph_service.py    # 图谱主服务
│   │   │   │   ├── entity_extractor.py # 实体提取
│   │   │   │   ├── relation_builder.py # 关系构建
│   │   │   │   └── graph_retriever.py  # 图谱检索
│   │   │   ├── llm/         # LLM服务
│   │   │   │   ├── __init__.py
│   │   │   │   ├── llm_service.py      # LLM主服务
│   │   │   │   └── embedding.py        # 嵌入服务
│   │   │   └── document/    # 文档服务
│   │   │       ├── __init__.py
│   │   │       ├── loader.py           # 文档加载
│   │   │       ├── splitter.py         # 文档分割
│   │   │       └── processor.py        # 文档处理
│   │   └── db/             # 数据库
│   │       └── session.py   # 数据库会话
│   ├── tests/              # 测试
│   │   └── test_rag_service.py
│   ├── main.py             # 应用入口
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                # 前端应用
│   ├── src/
│   │   ├── components/      # 组件
│   │   │   └── ChatBox.tsx # 聊天组件
│   │   ├── pages/           # 页面
│   │   │   ├── HomePage.tsx       # 主页
│   │   │   └── DocumentsPage.tsx  # 文档管理页
│   │   ├── services/        # API服务
│   │   │   └── api.ts      # API客户端
│   │   ├── App.tsx          # 应用组件
│   │   ├── index.tsx        # 入口文件
│   │   └── index.css        # 全局样式
│   ├── public/
│   │   └── index.html
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   └── .env
├── tests/                   # 集成测试
│   └── api_test.py          # API测试脚本
├── docker-compose.yml       # Docker编排
├── .env.example            # 环境变量示例
├── start.sh                # 启动脚本
├── README.md               # 项目文档
├── DEPLOYMENT.md           # 部署文档
└── plan.md                 # 本文件
```

## 核心功能实现

### 1. RAG系统（检索增强生成）

#### 功能描述
- 文档上传和解析
- 文本分块和向量化
- 向量存储和相似性检索
- 基于检索结果的答案生成

#### 技术实现
- **文档加载**: 支持PDF, TXT, MD, DOCX
- **文本分块**: 基于字符的智能分块（512字符，50重叠）
- **向量化**: OpenAI text-embedding-ada-002
- **向量存储**: ChromaDB
- **检索**: 相似性搜索（Top-K=5）
- **生成**: GPT-4

#### 文件位置
- `backend/app/services/rag/rag_service.py`
- `backend/app/services/rag/vector_store.py`
- `backend/app/services/rag/retriever.py`

### 2. GraphRAG系统（图谱增强生成）

#### 功能描述
- 实体提取和识别
- 关系抽取和构建
- 知识图谱存储（Neo4j）
- 图谱遍历和推理
- 基于图谱的答案生成

#### 技术实现
- **实体提取**: LLM驱动的实体识别
- **关系抽取**: 自动识别实体间关系
- **图谱存储**: Neo4j图数据库
- **图谱检索**: Cypher查询
- **混合推理**: 结合向量检索和图谱推理

#### 文件位置
- `backend/app/services/graphrag/graph_service.py`
- `backend/app/services/graphrag/entity_extractor.py`
- `backend/app/services/graphrag/relation_builder.py`

### 3. 聊天系统

#### 功能描述
- 实时对话界面
- 多轮对话管理
- 对话历史存储
- 流式响应
- 消息来源展示

#### API端点
- `POST /api/v1/chat/send` - 发送消息
- `GET /api/v1/chat/conversations` - 获取对话列表
- `GET /api/v1/chat/conversations/{id}/messages` - 获取消息
- `DELETE /api/v1/chat/conversations/{id}` - 删除对话

#### 文件位置
- `backend/app/api/chat.py`
- `frontend/src/components/ChatBox.tsx`
- `frontend/src/pages/HomePage.tsx`

### 4. 文档管理系统

#### 功能描述
- 文档上传（多格式支持）
- 文档处理（分块、向量化、图谱构建）
- 文档列表查看
- 文档删除
- 处理状态跟踪

#### API端点
- `POST /api/v1/documents/upload` - 上传文档
- `POST /api/v1/documents/process` - 处理文档
- `GET /api/v1/documents/list` - 获取文档列表
- `DELETE /api/v1/documents/{id}` - 删除文档
- `GET /api/v1/documents/stats` - 获取统计信息

#### 文件位置
- `backend/app/api/documents.py`
- `frontend/src/pages/DocumentsPage.tsx`

## 数据库设计

### PostgreSQL表结构

#### conversations（对话表）
```sql

- id: 主键
- title: 对话标题
- created_at: 创建时间
- updated_at: 更新时间
```

#### messages（消息表）
```sql

- id: 主键
- conversation_id: 对话ID（外键）
- role: 角色（user/assistant）
- content: 内容
- sources: 来源（JSON）
- created_at: 创建时间
```

#### documents（文档表）
```sql

- id: 主键
- filename: 文件名
- original_filename: 原始文件名
- file_size: 文件大小
- status: 状态（processing/completed/failed）
- chunk_count: 文本块数量
- created_at: 创建时间
```

### Neo4j图结构

#### 节点类型
- Entity（实体）
- Document（文档）
- Concept（概念）

#### 关系类型
- RELATED_TO（相关）
- MENTIONED_IN（提及）
- PART_OF（部分）

### ChromaDB集合
- documents（文档向量）
- 集合名: default

## 部署架构

### Docker服务

1. **frontend** - React前端应用（Nginx）
2. **backend** - FastAPI后端服务
3. **db** - PostgreSQL数据库
4. **redis** - Redis缓存
5. **chroma** - ChromaDB向量数据库
6. **neo4j** - Neo4j图数据库

### 网络配置
- 所有服务在同一个Docker网络中
- 服务间通过服务名通信
- 前端通过Nginx代理API请求

### 端口映射
- 80: Frontend (Nginx)
- 8000: Backend API
- 8001: ChromaDB
- 5432: PostgreSQL
- 6379: Redis
- 7474: Neo4j HTTP
- 7687: Neo4j Bolt

## 开发进度

### ✅ 已完成
- [x] 项目结构设计
- [x] 后端API框架（FastAPI）
- [x] 前端UI框架（React + Ant Design）
- [x] Docker配置
- [x] 数据库模型设计
- [x] RAG服务实现
- [x] GraphRAG服务实现
- [x] 聊天功能实现
- [x] 文档管理功能实现
- [x] API集成测试
- [x] 部署文档编写

### 🚀 待优化
- [ ] 性能优化（缓存、索引）
- [ ] 安全加固（认证、授权）
- [ ] 监控和日志
- [ ] 单元测试完善
- [ ] CI/CD流程

## 测试策略

### 单元测试
- RAG服务测试
- GraphRAG服务测试
- LLM服务测试
- 文档处理测试

### 集成测试
- API端点测试
- 前后端集成测试
- 数据库操作测试

### 手动测试
- 用户界面测试
- 功能完整性测试
- 性能压力测试

### 测试文件
- `backend/tests/test_rag_service.py`
- `tests/api_test.py`

## 性能指标

### 目标性能
- API响应时间: < 2秒
- 文档处理时间: < 30秒/文档
- 并发支持: 100+ 用户
- 可用性: 99.9%

### 优化策略
- Redis缓存常用查询
- 向量检索优化（Top-K调整）
- 数据库索引优化
- 前端资源懒加载

## 安全措施

### 认证和授权
- JWT令牌认证
- API密钥验证
- CORS配置

### 数据安全
- 数据加密存储
- SQL注入防护
- XSS攻击防护
- CSRF保护

### 访问控制
- 速率限制
- IP白名单
- 审计日志

## 维护计划

### 日常维护
- 日志监控
- 性能监控
- 错误追踪
- 数据备份

### 定期更新
- 依赖包更新
- 安全补丁
- 功能优化

### 扩展计划
- 水平扩展支持
- 负载均衡
- 分布式部署

## 技术债务

### 已知限制
1. 前端缺少TypeScript类型定义完善
2. 测试覆盖率需要提升
3. 缺少完整的错误处理
4. 性能监控未实现

### 改进计划
1. 完善TypeScript类型
2. 增加单元测试覆盖率
3. 实现全局错误处理
4. 集成APM工具

## 参考资源

### 技术文档
- [FastAPI官方文档](https://fastapi.tiangolo.com/)
- [React官方文档](https://react.dev/)
- [LangChain文档](https://python.langchain.com/)
- [LlamaIndex文档](https://docs.llamaindex.ai/)
- [Neo4j文档](https://neo4j.com/docs/)

### 相关论文
- RAG: "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"
- GraphRAG: "From Local to Global: A Graph RAG Approach..."

---

**项目状态**: 开发完成，测试进行中
**最后更新**: 2026-01-19
**负责人**: AI开发团队

