# 智能客服系统 - 部署与测试指南

## 📋 目录
1. [环境要求](#环境要求)
2. [快速开始](#快速开始)
3. [本地开发](#本地开发)
4. [Docker部署](#docker部署)
5. [功能测试](#功能测试)
6. [常见问题](#常见问题)

---

## 🔧 环境要求

### 系统要求
- **操作系统**: Linux, macOS, Windows (支持Docker)
- **Docker**: >= 20.10
- **Docker Compose**: >= 2.0
- **Node.js**: >= 18.0 (本地开发)
- **Python**: >= 3.12 (本地开发)

### 必需的API密钥
- **OpenAI API Key**: 用于LLM和文本嵌入
- **其他可选**: Hugging Face, Cohere等（根据需求配置）

---

## 🚀 快速开始

### 1. 克隆项目
```bash
git clone <repository-url>
cd smart-customer-service
```

### 2. 配置环境变量
```bash
# 复制环境变量模板
cp .env.example .env

# 编辑.env文件，设置以下关键配置：
# - OPENAI_API_KEY=your_openai_api_key_here
# - POSTGRES_PASSWORD=your_secure_password
# - NEO4J_PASSWORD=your_neo4j_password
```

### 3. 一键启动
```bash
# 使用提供的启动脚本
./start.sh

# 或手动启动
docker-compose up -d
```

### 4. 访问应用
- **前端界面**: http://localhost
- **后端API**: http://localhost:8000
- **API文档**: http://localhost:8000/docs
- **Neo4j控制台**: http://localhost:7474

---

## 💻 本地开发

### 后端开发

#### 1. 安装依赖
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### 2. 配置数据库
```bash
# 确保PostgreSQL、Redis、Neo4j正在运行
# 或使用Docker启动依赖服务
docker-compose up -d postgres redis neo4j
```

#### 3. 启动后端服务
```bash
# 运行FastAPI开发服务器
uvicorn app.main:app --reload --port 8000

# 或使用提供的脚本
python -m uvicorn app.main:app --reload
```

#### 4. 运行测试
```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_rag.py -v

# 运行测试并生成覆盖率报告
pytest --cov=app --cov-report=html
```

### 前端开发

#### 1. 安装依赖
```bash
cd frontend
npm install
```

#### 2. 启动开发服务器
```bash
# Vite开发服务器（默认端口5173）
npm run dev

# 访问 http://localhost:5173
```

#### 3. 构建生产版本
```bash
# 构建优化后的生产版本
npm run build

# 预览生产构建
npm run preview
```

---

## 🐳 Docker部署

### 完整部署流程

#### 1. 构建镜像
```bash
# 构建所有服务镜像
docker-compose build

# 构建特定服务
docker-compose build backend
docker-compose build frontend
```

#### 2. 启动服务
```bash
# 启动所有服务（后台运行）
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

#### 3. 服务健康检查
```bash
# 检查所有服务状态
docker-compose ps

# 测试后端API
curl http://localhost:8000/api/health

# 测试前端
curl http://localhost/
```

#### 4. 停止服务
```bash
# 停止所有服务
docker-compose down

# 停止并删除数据卷（谨慎使用）
docker-compose down -v
```

### Docker命令参考

```bash
# 查看服务日志
docker-compose logs backend
docker-compose logs frontend
docker-compose logs -f  # 实时跟踪

# 进入容器调试
docker-compose exec backend bash
docker-compose exec frontend sh

# 重启服务
docker-compose restart backend

# 查看资源使用情况
docker stats
```

---

## 🧪 功能测试

### 1. API测试

#### 使用Swagger UI
访问 http://localhost:8000/docs 进行交互式API测试

#### 使用curl测试

**健康检查**
```bash
curl http://localhost:8000/api/health
```

**用户登录**
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin123"}'
```

**创建对话**
```bash
curl -X POST http://localhost:8000/api/v1/conversations \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "测试对话"}'
```

**发送消息**
```bash
curl -X POST http://localhost:8000/api/v1/conversations/1/messages \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"content": "什么是智能客服？"}'
```

### 2. 前端功能测试

#### 浏览器测试清单

**聊天功能**
- [ ] 创建新对话
- [ ] 发送消息并接收回复
- [ ] 查看消息历史
- [ ] 测试流式响应

**知识库功能**
- [ ] 上传文档
- [ ] 查看文档列表
- [ ] 搜索知识库
- [ ] 删除文档

**知识图谱功能**
- [ ] 查看图谱统计
- [ ] 搜索实体
- [ ] 查看子图
- [ ] 可视化展示

**数据看板功能**
- [ ] 查看统计数据
- [ ] 查看最近活动
- [ ] 查看系统状态

### 3. 单元测试

#### 运行后端测试
```bash
cd backend

# 运行所有测试
pytest -v

# 运行RAG测试
pytest tests/test_rag.py -v

# 运行GraphRAG测试
pytest tests/test_graphrag.py -v

# 运行API测试
pytest tests/test_api.py -v

# 生成覆盖率报告
pytest --cov=app --cov-report=html --cov-report=term
```

#### 运行前端测试
```bash
cd frontend

# 运行测试（如果配置了测试框架）
npm test

# 运行linting
npm run lint
```

### 4. 集成测试

#### 端到端测试流程

**完整对话流程**
```bash
1. 用户登录
2. 创建对话
3. 上传文档到知识库
4. 发送问题
5. 验证RAG检索结果
6. 验证GraphRAG增强效果
7. 检查知识图谱更新
```

**文档处理流程**
```bash
1. 上传PDF/Word文档
2. 验证文档解析
3. 检查向量数据库存储
4. 验证知识图谱实体提取
5. 测试检索效果
```

---

## 🔍 监控与调试

### 查看日志

#### Docker日志
```bash
# 所有服务日志
docker-compose logs

# 特定服务日志
docker-compose logs backend
docker-compose logs frontend
docker-compose logs postgres

# 实时跟踪日志
docker-compose logs -f backend
```

#### 应用日志
```bash
# 后端日志目录
ls -la backend/logs/

# 查看特定日志文件
tail -f backend/logs/app.log
tail -f backend/logs/error.log
```

### 性能监控

#### 数据库监控
```bash
# PostgreSQL
docker-compose exec postgres psql -U admin -d smart_cs
SELECT * FROM pg_stat_activity;

# Redis
docker-compose exec redis redis-cli INFO

# Neo4j
# 访问 http://localhost:7474
# 用户名: neo4j, 密码: password123
```

#### API性能
```bash
# 使用Apache Bench进行压力测试
ab -n 1000 -c 10 http://localhost:8000/api/health

# 使用wrk进行性能测试
wrk -t12 -c400 -d30s http://localhost:8000/api/v1/conversations
```

---

## ❓ 常见问题

### 1. 服务无法启动

**问题**: Docker容器启动失败
```bash
# 查看详细错误日志
docker-compose logs backend

# 常见原因：
# - 端口被占用：修改docker-compose.yml中的端口映射
# - 内存不足：增加Docker内存限制
# - 环境变量缺失：检查.env文件配置
```

### 2. API请求失败

**问题**: 后端API返回500错误
```bash
# 检查后端日志
docker-compose logs backend

# 检查数据库连接
docker-compose exec postgres ping localhost

# 验证环境变量
docker-compose exec backend env | grep OPENAI
```

### 3. 前端无法访问后端

**问题**: CORS错误或网络连接失败
```bash
# 检查Nginx配置
cat frontend/nginx.conf

# 验证后端服务
curl http://localhost:8000/api/health

# 检查CORS配置
# 在.env中设置正确的CORS_ORIGINS
```

### 4. 数据库连接失败

**问题**: 无法连接到PostgreSQL/Neo4j
```bash
# 检查数据库容器状态
docker-compose ps

# 测试数据库连接
docker-compose exec postgres psql -U admin -d smart_cs

# 检查网络配置
docker network inspect smart-cs-network
```

### 5. OpenAI API错误

**问题**: API密钥无效或额度不足
```bash
# 验证API密钥
docker-compose exec backend python -c "import os; print(os.getenv('OPENAI_API_KEY'))"

# 测试API连接
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer YOUR_API_KEY"
```

---

## 📊 性能优化建议

### 1. 数据库优化
- 为PostgreSQL创建适当索引
- 配置Redis缓存策略
- 优化Neo4j查询

### 2. 后端优化
- 启用API响应缓存
- 使用异步处理提高并发
- 实现请求限流

### 3. 前端优化
- 启用代码分割
- 实现懒加载
- 优化图片和资源

---

## 🔐 安全建议

1. **更改默认密码**: 修改.env中的所有默认密码
2. **启用HTTPS**: 生产环境配置SSL证书
3. **API认证**: 确保所有端点都需要认证
4. **数据备份**: 定期备份数据库
5. **日志监控**: 设置日志监控和告警

---

## 📞 技术支持

如遇到问题，请查看：
- GitHub Issues
- 项目文档：README.md
- API文档：http://localhost:8000/docs

---

**祝您使用愉快！** 🎉

