# 智能客服系统

基于混合检索增强生成（RAG + GraphRAG）的智能客服系统，使用 FastAPI + React + Docker 构建。

## 项目特性

- 混合检索：结合向量检索（Qdrant）和图谱检索（Neo4j）
- 实时对话：WebSocket风格的实时聊天体验
- 知识库管理：支持PDF、DOCX、TXT、MD文档上传和自动索引
- 用户认证：完整的JWT认证和权限管理
- 美观的UI：基于Ant Design的现代化界面
- Docker部署：一键启动所有服务

## 技术栈

### 后端
- **框架**: FastAPI
- **数据库**: PostgreSQL (用户数据), Neo4j (知识图谱), Qdrant (向量数据库)
- **认证**: JWT (JSON Web Tokens)
- **文档处理**: PyPDF, python-docx
- **RAG**: 自研混合检索引擎

### 前端
- **框架**: React 18
- **状态管理**: Redux Toolkit
- **UI组件**: Ant Design 5
- **路由**: React Router v6
- **HTTP客户端**: Axios

### 部署
- **容器化**: Docker & Docker Compose
- **反向代理**: Nginx

## 快速开始

### 前置要求

- Docker 20.10+
- Docker Compose 2.0+

### 一键启动

```bash
# 1. 克隆项目
git clone <repository_url>
cd smart-customer-service

# 2. 复制环境变量文件
cp .env.example .env

# 3. 启动所有服务
docker-compose up -d

# 4. 访问应用
# 前端: http://localhost:3000
# 后端API: http://localhost:8000
# API文档: http://localhost:8000/docs
# Neo4j浏览器: http://localhost:7474
```

### 本地开发

#### 后端开发

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 启动后端服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端开发

```bash
cd frontend

# 安装依赖
npm install

# 启动前端开发服务器
npm start
```

## 功能说明

### 1. 用户认证
- 用户注册/登录
- JWT令牌管理
- 自动刷新机制

### 2. 智能对话
- 支持RAG和纯对话两种模式
- 三种检索模式：
  - **Hybrid**: 混合检索（推荐）
  - **Vector**: 仅向量检索
  - **Graph**: 仅图谱检索
- 对话历史管理
- 来源引用展示

### 3. 知识库管理
- 文档上传（支持拖拽）
- 自动文本提取和分块
- 向量化索引
- 图谱构建
- 文档重新索引

### 4. 数据可视化
- 检索结果展示
- 置信度评分
- 知识图谱可视化（开发中）

## API文档

启动后端服务后，访问以下地址查看完整API文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 配置说明

主要配置项位于 `.env` 文件：

```env
# 数据库配置
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password

# Neo4j配置
NEO4J_HOST=neo4j
NEO4J_BOLT_PORT=7687

# Qdrant配置
QDRANT_HOST=qdrant
QDRANT_PORT=6333

# OpenAI配置（可选）
OPENAI_API_KEY=your_api_key
```

## 测试

### 后端测试

```bash
cd backend
pytest tests/
```

### 前端测试

```bash
cd frontend
npm test
```

## 部署

### Docker部署

```bash
docker-compose -f docker-compose.prod.yml up -d
```

### 生产环境注意事项

1. 修改 `.env` 中的敏感配置
2. 使用强密码和SECRET_KEY
3. 配置HTTPS
4. 设置资源限制
5. 配置日志收集

## 项目结构

```
smart-customer-service/
├── backend/                # 后端代码
│   ├── app/
│   │   ├── api/           # API路由
│   │   ├── core/          # 核心配置
│   │   ├── models/        # 数据模型
│   │   ├── services/      # 业务服务
│   │   └── utils/         # 工具函数
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/              # 前端代码
│   ├── src/
│   │   ├── components/    # React组件
│   │   ├── pages/         # 页面组件
│   │   ├── store/         # Redux状态
│   │   └── utils/         # 工具函数
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## 常见问题

### Q: 如何重置数据库？

```bash
docker-compose down -v
docker-compose up -d
```

### Q: 如何查看日志？

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f frontend
```

### Q: 如何备份数据？

```bash
# 备份PostgreSQL
docker-compose exec postgres pg_dump -U postgres smart_customer_service > backup.sql

# 恢复PostgreSQL
docker-compose exec -T postgres psql -U postgres smart_customer_service < backup.sql
```

## 贡献指南

欢迎提交Issue和Pull Request！

## 许可证

MIT License

## 联系方式

- 项目地址: <repository_url>
- 问题反馈: <issues_url>

