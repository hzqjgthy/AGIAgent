# 📚 智能客服系统 - 开发者指南

> 本文档面向希望参与项目开发或深入了解系统架构的开发者

---

## 🏗️ 系统架构详解

### 整体架构

本系统采用微服务架构，前后端分离设计：

```
┌──────────────────────────────────────────────────────────┐
│                    前端层 (Frontend)                      │
│  React 18 + Redux Toolkit + Ant Design                   │
│  - 用户界面交互                                           │
│  - 状态管理                                               │
│  - API 调用封装                                           │
└─────────────────────┬────────────────────────────────────┘
                      │ REST API
                      ↓
┌──────────────────────────────────────────────────────────┐
│                   后端层 (Backend)                        │
│  FastAPI + Pydantic + SQLAlchemy                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ API网关  │→ │ 业务逻辑 │→ │ 数据访问 │              │
│  └──────────┘  └──────────┘  └──────────┘              │
└─────────┬──────────────┬──────────────┬─────────────────┘
          │              │              │
    ┌─────┴─────┐  ┌─────┴─────┐  ┌────┴─────┐
    ↓           ↓  ↓           ↓  ↓          ↓
┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
│PostgreSQL│ │Neo4j │ │ Qdrant │ │  OpenAI │
│(业务数据)│ │(知识图谱)│ │(向量检索)│ │(LLM)  │
└────────┘ └────────┘ └────────┘ └────────┘
```

---

## 🔧 技术选型理由

### 后端技术栈

| 技术 | 版本 | 用途 | 选型理由 |
|------|------|------|----------|
| FastAPI | 0.109.0 | Web框架 | 高性能、异步支持、自动API文档 |
| SQLAlchemy | 2.0.25 | ORM | 功能强大、类型安全、异步支持 |
| Pydantic | 2.5.3 | 数据验证 | 自动数据验证、类型提示 |
| Qdrant | 1.7.0 | 向量数据库 | 高性能、易部署、支持过滤 |
| Neo4j | 5.14.0 | 图数据库 | 图查询语言强大、关系推理 |

### 前端技术栈

| 技术 | 版本 | 用途 | 选型理由 |
|------|------|------|----------|
| React | 18.2.0 | UI框架 | 组件化、生态丰富 |
| Redux Toolkit | 2.0.1 | 状态管理 | 简化Redux、内置Immer |
| Ant Design | 5.12.8 | UI组件库 | 企业级、组件完整 |

---

## 📦 核心模块解析

### 1. RAG 检索引擎

#### 1.1 向量检索 (VectorRAG)

**位置**: `backend/app/services/rag/vector_rag.py`

**核心功能**:
- 文档向量化
- 语义相似度检索
- 结果过滤和排序

**实现原理**:
```python
# 文档索引流程
document → text_splitting → embedding → vector_storage

# 检索流程
query → embedding → similarity_search → result_ranking
```

**关键方法**:
- `index_document()`: 索引单个文档
- `search()`: 执行向量检索
- `delete_document()`: 删除文档索引

#### 1.2 图检索 (GraphRAG)

**位置**: `backend/app/services/graphrag/graph_rag.py`

**核心功能**:
- 知识图谱构建
- 实体关系提取
- 图谱查询和推理

**实现原理**:
```python
# 图谱构建流程
document → entity_extraction → relationship_building → graph_storage

# 检索流程
query → entity_extraction → graph_traversal → context_assembly
```

**关键方法**:
- `index_document()`: 构建文档知识图谱
- `search()`: 执行图谱检索
- `query_relationships()`: 查询实体关系

#### 1.3 混合检索 (HybridRAG)

**位置**: `backend/app/services/rag/hybrid_rag.py`

**核心功能**:
- 协调向量检索和图谱检索
- 结果融合和重排序
- 上下文增强

**融合策略**:
```python
# 加权融合
final_score = vector_score * 0.6 + graph_score * 0.4

# 去重和排序
unique_results = remove_duplicates([vector_results, graph_results])
ranked_results = sort_by_score(unique_results)
```

### 2. 认证系统

**位置**: `backend/app/utils/auth.py`, `backend/app/api/auth.py`

**认证流程**:
```python
# 注册流程
username/password → validation → password_hashing → user_creation

# 登录流程
username/password → verification → token_generation → response

# 令牌验证
token → decoding → user_query → authentication_result
```

**安全特性**:
- bcrypt 密码哈希
- JWT 令牌认证
- 令牌过期机制
- 密码强度验证

### 3. 会话管理

**位置**: `backend/app/api/chat.py`

**会话生命周期**:
```python
creation → message_addition → context_update → completion
```

**上下文管理**:
- 维护最近N条消息
- 滑动窗口策略
- 上下文压缩

---

## 🔄 数据流详解

### 聊天请求流程

```
1. 用户发送消息
   ↓
2. 前端Redux状态更新
   ↓
3. API调用 (POST /api/v1/chat/chat)
   ↓
4. 后端认证验证
   ↓
5. 会话管理（创建或获取）
   ↓
6. 并行执行RAG检索
   ├─ 向量检索 (Qdrant)
   └─ 图谱检索 (Neo4j)
   ↓
7. 结果融合和重排序
   ↓
8. LLM生成答案
   ↓
9. 保存消息历史
   ↓
10. 返回响应
   ↓
11. 前端更新UI
```

### 文档上传流程

```
1. 用户选择文件
   ↓
2. 前端文件验证
   ↓
3. 上传到后端 (POST /api/v1/documents/upload)
   ↓
4. 保存文件到存储
   ↓
5. 创建文档记录（状态：processing）
   ↓
6. 异步处理任务
   ├─ 文本提取
   ├─ 文本分块
   ├─ 向量化索引
   └─ 图谱构建
   ↓
7. 更新文档状态（indexed）
   ↓
8. 前端轮询状态更新
```

---

## 🧪 测试策略

### 单元测试

**测试框架**: pytest + pytest-asyncio

**覆盖范围**:
- API端点测试
- 业务逻辑测试
- 数据模型测试

**运行测试**:
```bash
cd backend
pytest tests/ -v --cov=app --cov-report=html
```

### 集成测试

**测试场景**:
- 完整聊天流程
- 文档上传到检索
- 用户认证流程

**运行集成测试**:
```bash
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

### 性能测试

**测试工具**:
- locust (负载测试)
- pytest-benchmark (性能基准)

**关键指标**:
- API响应时间
- 并发处理能力
- 检索准确率

---

## 🚀 部署指南

### Docker 部署

**构建镜像**:
```bash
docker-compose build
```

**启动服务**:
```bash
./start.sh
# 或
docker-compose up -d
```

**查看日志**:
```bash
docker-compose logs -f [service_name]
```

### 生产环境配置

**安全建议**:
1. 修改默认密码
2. 使用强密钥
3. 启用HTTPS
4. 配置防火墙
5. 定期备份数据

**性能优化**:
1. 调整数据库连接池
2. 配置Redis缓存
3. 启用CDN
4. 负载均衡

---

## 🔍 故障排查

### 常见问题

#### 1. 数据库连接失败

**症状**: API返回500错误，日志显示连接超时

**排查步骤**:
```bash
# 检查容器状态
docker-compose ps

# 检查数据库日志
docker-compose logs postgres

# 测试连接
docker-compose exec postgres psql -U admin -d smart_customer_service
```

**解决方案**:
- 确认容器正常运行
- 验证环境变量配置
- 检查网络连接

#### 2. 检索结果不准确

**症状**: RAG返回不相关的内容

**排查步骤**:
```python
# 检查向量索引
from app.services.rag.vector_rag import vector_rag_service
results = vector_rag_service.search("测试查询", top_k=5)
print(results)

# 检查图谱索引
from app.services.graphrag.graph_rag import graph_rag_service
results = graph_rag_service.search("测试查询")
print(results)
```

**解决方案**:
- 调整相似度阈值
- 优化文档分块策略
- 检查embedding质量

#### 3. 内存占用过高

**症状**: 容器OOM崩溃

**排查步骤**:
```bash
# 查看资源使用
docker stats

# 检查日志
docker-compose logs backend | grep "memory"
```

**解决方案**:
- 增加容器内存限制
- 优化批处理大小
- 实现结果缓存

---

## 📊 监控和日志

### 日志管理

**日志位置**:
- 后端: `logs/backend.log`
- 前端: 浏览器控制台
- Docker: `docker-compose logs`

**日志级别**:
- DEBUG: 详细调试信息
- INFO: 一般信息
- WARNING: 警告信息
- ERROR: 错误信息

### 性能监控

**关键指标**:
- API响应时间
- 检索准确率
- 用户满意度
- 系统资源使用

**监控工具**:
- Prometheus + Grafana
- ELK Stack
- 自定义仪表板

---

## 🤝 贡献流程

### 代码规范

**Python代码**:
- 遵循PEP 8
- 使用类型提示
- 编写文档字符串

**JavaScript代码**:
- 遵循ESLint规则
- 使用Prettier格式化
- 编写JSDoc注释

### 提交规范

**提交消息格式**:
```
<type>(<scope>): <subject>

<body>

<footer>
```

**类型**:
- feat: 新功能
- fix: 修复bug
- docs: 文档更新
- style: 代码格式
- refactor: 重构
- test: 测试
- chore: 构建/工具

### Pull Request流程

1. Fork项目
2. 创建特性分支
3. 编写代码和测试
4. 提交PR
5. 代码审查
6. 合并分支

---

## 📚 相关资源

### 官方文档
- [FastAPI文档](https://fastapi.tiangolo.com/)
- [React文档](https://reactjs.org/docs/)
- [Neo4j文档](https://neo4j.com/docs/)
- [Qdrant文档](https://qdrant.tech/documentation/)

### 学习资源
- [RAG技术指南](https://www.anthropic.com/index/retrieval-augmented-generation)
- [图数据库教程](https://neo4j.com/developer/graph-data-science/)
- [向量数据库最佳实践](https://qdrant.tech/articles/)

---

## 📞 联系方式

- 项目Issues: [GitHub Issues](https://github.com/your-username/smart-customer-service/issues)
- 邮件: support@example.com
- Discord: [Join Discord](https://discord.gg/example)

---

**最后更新**: 2025-01-22
**维护者**: Smart Customer Service Team

