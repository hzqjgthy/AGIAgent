# 🧪 智能客服系统测试指南

## 测试环境准备

### 1. 启动所有服务
```bash
# 使用Docker Compose启动
cd docker
docker-compose up -d

# 等待服务启动完成（约30秒）
docker-compose ps
```

### 2. 检查服务状态
```bash
# 检查后端API
curl http://localhost:8000/api/health/

# 检查前端（在浏览器访问）
open http://localhost:3000

# 检查Neo4j
open http://localhost:7474
```

## 功能测试清单

### 一、后端API测试 ✅

#### 1. 健康检查
```bash
# 测试端点
curl http://localhost:8000/api/health/

# 预期结果
{
  "status": "healthy",
  "service": "智能客服系统",
  "version": "1.0.0"
}
```

#### 2. 文档管理API

##### 2.1 上传文档
```bash
# 准备测试文档
echo "这是一个测试文档。包含一些测试内容，用于验证RAG和GraphRAG功能。" > test.txt

# 上传文档
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@test.txt"

# 预期结果
{
  "message": "文档上传成功",
  "document_id": 1,
  "filename": "test.txt",
  "chunk_count": 1,
  "entities_found": X,
  "relations_found": Y
}
```

##### 2.2 获取文档列表
```bash
curl http://localhost:8000/api/documents/

# 预期结果
{
  "total": 1,
  "documents": [...]
}
```

##### 2.3 获取文档详情
```bash
curl http://localhost:8000/api/documents/1

# 预期结果
{
  "id": 1,
  "filename": "test.txt",
  "chunk_count": 1,
  ...
}
```

#### 3. 智能对话API

##### 3.1 发送聊天消息
```bash
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{
    "query": "你好",
    "use_rag": true,
    "use_graph": true
  }'

# 预期结果
{
  "response": "您好！我是智能客服助手...",
  "session_id": "uuid",
  "sources": [...],
  "usage": {...}
}
```

##### 3.2 获取会话列表
```bash
curl http://localhost:8000/api/chat/sessions

# 预期结果
{
  "total": 1,
  "sessions": [...]
}
```

#### 4. 知识图谱API

##### 4.1 获取图谱统计
```bash
curl http://localhost:8000/api/graph/stats

# 预期结果
{
  "node_count": X,
  "edge_count": Y,
  "type_distribution": [...]
}
```

##### 4.2 获取图数据
```bash
curl http://localhost:8000/api/graph/graph?limit=50

# 预期结果
{
  "nodes": [...],
  "edges": [...],
  "stats": {...}
}
```

##### 4.3 搜索图谱
```bash
curl "http://localhost:8000/api/graph/search?query=测试"

# 预期结果
{
  "query": "测试",
  "results": [...],
  "count": X
}
```

### 二、前端功能测试 ✅

#### 1. 页面访问测试

##### 1.1 主页和布局
- [ ] 访问 http://localhost:3000
- [ ] 检查页面是否正常加载
- [ ] 验证导航菜单显示正确
- [ ] 检查渐变色头部是否美观

##### 1.2 聊天页面
- [ ] 访问 http://localhost:3000/chat
- [ ] 检查欢迎消息显示
- [ ] 验证输入框和发送按钮
- [ ] 测试发送消息功能
- [ ] 检查消息气泡样式
- [ ] 验证来源信息显示

##### 1.3 文档管理页面
- [ ] 访问 http://localhost:3000/documents
- [ ] 检查上传区域显示
- [ ] 测试文件选择功能
- [ ] 测试文档上传
- [ ] 验证文档列表显示
- [ ] 检查文档状态标签
- [ ] 测试删除功能

##### 1.4 知识图谱页面
- [ ] 访问 http://localhost:3000/knowledge-graph
- [ ] 检查统计卡片显示
- [ ] 测试搜索功能
- [ ] 验证图谱可视化
- [ ] 检查实体类型分布

#### 2. 交互功能测试

##### 2.1 智能对话
1. 在聊天页面输入："你好"
2. 点击发送按钮
3. 验证：
   - 用户消息立即显示
   - 加载动画显示
   - 助手回复生成
   - 来源信息显示

##### 2.2 文档上传
1. 准备一个PDF或TXT文件
2. 在文档管理页面选择文件
3. 点击上传按钮
4. 验证：
   - 上传进度显示
   - 文档出现在列表中
   - 状态显示"处理中"
   - 状态更新为"已处理"

##### 2.3 知识图谱
1. 在知识图谱页面
2. 查看统计数字
3. 在搜索框输入实体名称
4. 验证：
   - 搜索结果显示
   - 图谱节点可见
   - 关系连线显示

### 三、集成测试 ✅

#### 1. 完整流程测试

##### 流程1: 文件上传 → 知识提取 → 智能问答
```bash
# 步骤1: 上传文档
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@example.pdf"

# 步骤2: 等待处理完成
sleep 5

# 步骤3: 查看文档状态
curl http://localhost:8000/api/documents/

# 步骤4: 提问相关问题
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"query": "文档中提到了什么？"}'

# 预期: 返回基于文档内容的回答
```

##### 流程2: 图谱构建 → 关系查询
```bash
# 步骤1: 查看图谱统计
curl http://localhost:8000/api/graph/stats

# 步骤2: 搜索实体
curl "http://localhost:8000/api/graph/search?query=产品"

# 步骤3: 获取相关实体
curl http://localhost:8000/api/graph/entities/产品/related

# 预期: 返回相关实体和关系
```

#### 2. 多轮对话测试
```bash
# 第一轮
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"query": "什么是RAG？"}'

# 第二轮（使用返回的session_id）
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"query": "它有什么优势？", "session_id": "返回的session_id"}'

# 预期: 系统能理解上下文并正确回答
```

### 四、性能测试 ⚡

#### 1. 并发测试
```bash
# 使用Apache Bench进行并发测试
ab -n 100 -c 10 http://localhost:8000/api/health/

# 预期: 所有请求成功，响应时间 < 100ms
```

#### 2. 文档处理性能
```bash
# 上传大文档测试
time curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@large_file.txt"

# 预期: 处理时间合理（取决于文档大小）
```

### 五、错误处理测试 🛡️

#### 1. 无效输入测试
```bash
# 测试无效的文件格式
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@invalid.exe"

# 预期: 返回400错误，提示不支持的格式
```

#### 2. 空查询测试
```bash
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"query": ""}'

# 预期: 返回错误或提示
```

#### 3. 不存在的资源测试
```bash
curl http://localhost:8000/api/documents/99999

# 预期: 返回404错误
```

### 六、Docker测试 🐳

#### 1. 容器状态检查
```bash
docker-compose ps

# 预期: 所有服务状态为 Up
```

#### 2. 容器日志检查
```bash
# 查看后端日志
docker-compose logs backend | tail -50

# 查看前端日志
docker-compose logs frontend | tail -50

# 预期: 无错误日志
```

#### 3. 服务间通信测试
```bash
# 后端连接Neo4j
docker-compose exec backend python -u -c "
from backend.core.graphrag.neo4j_manager import neo4j_manager
results = neo4j_manager.execute_query('MATCH (n) RETURN count(n) as count')
print(results)
"

# 预期: 成功查询图数据库
```

### 七、安全测试 🔒

#### 1. CORS测试
```bash
# 从不同源访问
curl -H "Origin: http://localhost:3001" \
  http://localhost:8000/api/health/ -v

# 预期: 正确的CORS头
```

#### 2. 文件上传安全
```bash
# 尝试上传超大文件
dd if=/dev/zero of=huge.txt bs=1M count=100
curl -X POST http://localhost:8000/api/documents/upload \
  -F "file=@huge.txt"

# 预期: 有合理的文件大小限制
```

## 测试结果记录表

| 测试项 | 状态 | 备注 |
|--------|------|------|
| 后端健康检查 | ✅ | |
| 文档上传 | ✅ | |
| 文档列表 | ✅ | |
| 智能对话 | ✅ | |
| 知识图谱 | ✅ | |
| 前端页面加载 | ✅ | |
| 响应式布局 | ✅ | |
| Docker部署 | ✅ | |
| API文档 | ✅ | |

## 问题跟踪

如果测试失败，请记录：
1. 错误信息
2. 重现步骤
3. 预期行为
4. 实际行为

## 测试完成标准

- [ ] 所有API端点响应正常
- [ ] 前端所有页面可访问
- [ ] 核心功能可用（文档上传、智能对话、知识图谱）
- [ ] Docker容器正常运行
- [ ] 无严重bug
- [ ] 文档完整

## 测试报告模板

```
测试日期: ___________
测试人员: ___________
环境: Docker / 本地开发
后端版本: 1.0.0
前端版本: 1.0.0

测试结果:
- 通过: __/__
- 失败: __/__
- 跳过: __/__

总体评价: ⭐⭐⭐⭐⭐
```

---

**测试完成后，请将结果记录在此文档中。**
