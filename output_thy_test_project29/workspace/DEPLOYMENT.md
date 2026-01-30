# 🚀 智能客服系统部署指南

## 📋 目录
- [系统要求](#系统要求)
- [快速部署](#快速部署)
- [详细配置](#详细配置)
- [功能测试](#功能测试)
- [常见问题](#常见问题)
- [系统监控](#系统监控)

## 💻 系统要求

### 硬件要求
- CPU: 4核心以上
- 内存: 8GB以上（建议16GB）
- 磁盘: 50GB以上可用空间

### 软件要求
- Docker: 20.10+
- Docker Compose: 2.0+
- OpenAI API Key（必需）

## ⚡ 快速部署

### 步骤1: 准备环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑.env文件，设置以下关键配置
nano .env
```

**必须配置的参数：**
```env
OPENAI_API_KEY=sk-your-openai-api-key-here  # 必需
SECRET_KEY=your-random-secret-key-here       # 必需，用于JWT加密
```

### 步骤2: 启动系统

```bash
# 开发环境部署
./scripts/deploy.sh dev

# 生产环境部署
./scripts/deploy.sh prod
```

### 步骤3: 验证部署

```bash
# 检查服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend
docker-compose logs -f frontend
```

### 步骤4: 访问系统

- **前端界面**: http://localhost:3000
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **Neo4j浏览器**: http://localhost:7474 (neo4j/password)

## 🔧 详细配置

### 数据库配置

#### PostgreSQL
- 默认端口: 5432
- 数据库名: customer_service
- 用户名: postgres
- 密码: postgres

#### Neo4j
- HTTP端口: 7474
- Bolt端口: 7687
- 用户名: neo4j
- 密码: password

**修改Neo4j密码（生产环境必须）：**
```bash
docker-compose exec neo4j cypher-shell -u neo4j -p password
# 执行: ALTER USER neo4j SET PASSWORD 'new-password';
```

#### ChromaDB
- 数据存储: `backend/chroma_db`
- 持久化: 自动保存到本地

#### Redis
- 端口: 6379
- 用途: 缓存和会话管理

### RAG配置

在 `.env` 文件中调整RAG参数：

```env
# 文档分块配置
CHUNK_SIZE=512              # 分块大小
CHUNK_OVERLAP=50            # 重叠大小
TOP_K_RETRIEVAL=5           # 检索Top-K结果

# 向量检索配置
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
```

### GraphRAG配置

```env
# GraphRAG开关
GRAPH_RAG_ENABLED=true

# 实体抽取配置
ENTITY_EXTRACTION_BATCH_SIZE=10
```

## 🧪 功能测试

### 1. 健康检查

```bash
# 后端健康检查
curl http://localhost:8000/health

# 预期响应:
# {"status":"healthy","service":"智能客服系统","version":"1.0.0"}
```

### 2. 上传测试文档

访问 http://localhost:3000/documents，上传以下测试文件：

**示例文档内容：**
```
智能客服系统使用指南

1. 系统概述
智能客服系统是基于RAG和GraphRAG技术的企业级客服解决方案。

2. 主要功能
- 智能问答：基于知识库的自然语言问答
- 知识管理：支持多种文档格式的上传和索引
- 数据分析：实时监控系统和用户行为

3. 技术架构
- 后端：FastAPI + PostgreSQL + Neo4j
- 前端：React + TypeScript + Tailwind CSS
- AI引擎：OpenAI GPT-4 + LangChain
```

### 3. 测试智能对话

访问 http://localhost:3000，尝试以下问题：

```
Q: 智能客服系统有哪些主要功能？
A: [系统应该基于上传的文档回答]

Q: 系统使用了哪些技术栈？
A: [系统应该列出FastAPI、React、Neo4j等]

Q: 如何上传文档？
A: [系统应该说明文档上传的步骤]
```

### 4. 查看知识图谱

访问 http://localhost:7474，执行Cypher查询：

```cypher
// 查看所有实体
MATCH (n:Entity) RETURN n LIMIT 25

// 查看实体关系
MATCH (e1:Entity)-[r]->(e2:Entity) 
RETURN e1, r, e2 LIMIT 25

// 统计节点数量
MATCH (n) RETURN count(n) as total_nodes
```

### 5. API测试

使用提供的API文档 http://localhost:8000/docs 测试：

**聊天接口：**
```bash
curl -X POST "http://localhost:8000/api/v1/chat/stream" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "什么是智能客服系统？",
    "conversation_id": null,
    "use_rag": true,
    "use_graph": true
  }'
```

**文档上传：**
```bash
curl -X POST "http://localhost:8000/api/v1/documents/upload" \
  -F "file=@test.txt" \
  -F "title=测试文档"
```

## 🔍 系统监控

### 查看日志

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f neo4j

# 查看最近100行
docker-compose logs --tail=100 backend
```

### 性能监控

访问 http://localhost:3000/dashboard 查看：
- 总查询数
- 成功率
- 平均响应时间
- RAG使用率
- GraphRAG使用率

### 数据库监控

**PostgreSQL：**
```bash
docker-compose exec postgres psql -U postgres -d customer_service
# 查看表大小
\dt+
# 查看连接数
SELECT count(*) FROM pg_stat_activity;
```

**Neo4j：**
```bash
# 访问 http://localhost:7474
# 查看系统信息
:sysinfo
```

## ❓ 常见问题

### Q1: Docker容器启动失败

**问题**: `docker-compose up` 报错

**解决方案**:
```bash
# 清理旧容器和镜像
docker-compose down -v
docker system prune -a

# 重新构建
docker-compose build --no-cache
docker-compose up -d
```

### Q2: OpenAI API调用失败

**问题**: 提示API密钥无效

**解决方案**:
```bash
# 检查.env文件
cat .env | grep OPENAI_API_KEY

# 确保密钥正确且没有多余空格
OPENAI_API_KEY=sk-your-key-here
```

### Q3: Neo4j连接失败

**问题**: 无法连接到Neo4j

**解决方案**:
```bash
# 检查Neo4j是否运行
docker-compose ps neo4j

# 查看Neo4j日志
docker-compose logs neo4j

# 等待Neo4j完全启动（可能需要1-2分钟）
docker-compose logs -f neo4j
```

### Q4: 前端无法连接后端

**问题**: 前端显示网络错误

**解决方案**:
```bash
# 检查后端是否运行
curl http://localhost:8000/health

# 检查CORS配置
# backend/app/main.py 中的 CORS 配置应该允许前端域名

# 重新启动后端
docker-compose restart backend
```

### Q5: 文档上传失败

**问题**: 上传文档时报错

**解决方案**:
```bash
# 检查文件权限
ls -la backend/uploads

# 确保文件格式支持（.pdf, .docx, .txt, .md）
# 检查文件大小（默认最大10MB）

# 查看后端日志
docker-compose logs backend | grep upload
```

### Q6: ChromaDB向量检索失败

**问题**: RAG检索返回空结果

**解决方案**:
```bash
# 检查ChromaDB数据目录
ls -la backend/chroma_db

# 重新索引文档
# 在前端点击"重新索引"按钮

# 或者通过API重新索引
curl -X POST "http://localhost:8000/api/v1/documents/{doc_id}/reindex"
```

### Q7: 内存不足

**问题**: 系统运行缓慢或崩溃

**解决方案**:
```bash
# 增加Docker内存限制
# 编辑docker-compose.yml，为每个服务添加资源限制

# 示例：
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
```

## 🔐 安全加固

### 生产环境必须做的配置

1. **修改默认密码**
```bash
# PostgreSQL
POSTGRES_PASSWORD=your-strong-password

# Neo4j
NEO4J_PASSWORD=your-strong-password

# JWT密钥
SECRET_KEY=your-random-64-character-secret-key
```

2. **配置CORS**
```python
# backend/app/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=['https://your-domain.com'],  # 限制域名
    allow_credentials=True,
    allow_methods=['GET', 'POST'],
    allow_headers=['*'],
)
```

3. **启用HTTPS**
```bash
# 使用nginx配置SSL证书
# 参考nginx/nginx.conf配置
```

4. **限制API访问**
```python
# 添加用户认证中间件
# 实现JWT token验证
```

## 📊 性能优化

### 1. 数据库优化

```sql
-- PostgreSQL索引
CREATE INDEX idx_messages_conversation ON messages(conversation_id);
CREATE INDEX idx_documents_status ON documents(status);

-- Neo4j索引
CREATE INDEX ON :Entity(id);
CREATE INDEX ON :Document(id);
```

### 2. 缓存策略

```python
# 启用Redis缓存
# 在config.py中配置
REDIS_HOST=redis
REDIS_PORT=6379
```

### 3. 负载均衡

```bash
# 扩展后端实例
docker-compose up -d --scale backend=3

# 使用nginx负载均衡
# 参考docker-compose.prod.yml
```

## 🎯 下一步

部署完成后，你可以：

1. **上传企业文档**: 添加你的产品文档、FAQ等
2. **自定义提示词**: 在 `chat_engine.py` 中修改系统提示词
3. **优化检索**: 调整RAG参数以获得更好的检索效果
4. **添加功能**: 扩展API和前端功能
5. **集成认证**: 实现用户登录和权限管理
6. **监控告警**: 配置系统监控和告警机制

## 📞 技术支持

如遇到问题，请查看：
1. 系统日志: `docker-compose logs`
2. API文档: http://localhost:8000/docs
3. Neo4j日志: http://localhost:7474
4. 项目README.md

---

**祝你部署成功！** 🎉

