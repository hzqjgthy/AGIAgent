# 智能客服系统 - 后端

基于 FastAPI + RAG + GraphRAG 的智能客服后端服务。

## 技术栈

- **FastAPI**: 现代化Python Web框架
- **SQLAlchemy**: ORM框架
- **PostgreSQL**: 关系型数据库
- **Neo4j**: 图数据库
- **ChromaDB**: 向量数据库
- **Redis**: 缓存
- **LangChain**: LLM应用框架
- **OpenAI API**: 大语言模型

## 快速开始

### 环境要求

- Python 3.12+
- PostgreSQL 15+
- Neo4j 5+
- Redis 7+

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，填入必要的配置
```

### 启动服务

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 运行测试

```bash
pytest tests/ -v --cov=app
```

## 项目结构

```
backend/
├── app/
│   ├── api/
│   │   └── routers/        # API路由
│   ├── core/               # 核心配置
│   ├── database/           # 数据库连接
│   ├── models/             # 数据模型
│   ├── services/           # 业务逻辑
│   │   ├── rag/           # RAG服务
│   │   ├── graphrag/      # GraphRAG服务
│   │   └── llm/           # LLM服务
│   └── utils/             # 工具函数
├── tests/                  # 测试文件
├── main.py                # 应用入口
└── requirements.txt       # Python依赖
```

## API文档

启动服务后访问 http://localhost:8000/docs 查看完整的API文档。

### 主要API端点

- `GET /health` - 健康检查
- `POST /api/chat/completions` - 聊天补全
- `GET /api/knowledge/stats` - 知识库统计
- `POST /api/knowledge/search` - 知识检索
- `GET /api/admin/stats` - 管理员统计

## 核心服务

### RAG服务

使用ChromaDB进行向量检索，支持语义搜索。

### GraphRAG服务

使用Neo4j构建知识图谱，理解实体关系。

### 聊天服务

整合RAG和GraphRAG，提供智能对话能力。

## 开发指南

### 代码规范

- 使用Type Hints
- 编写Docstrings
- 遵循PEP 8规范
- 编写单元测试

### 数据库迁移

```bash
# 创建迁移
alembic revision --autogenerate -m "描述"

# 执行迁移
alembic upgrade head
```

## 部署

### Docker部署

```bash
docker build -t intelligent-cs-backend .
docker run -p 8000:8000 intelligent-cs-backend
```

### 使用Docker Compose

```bash
docker-compose up -d backend
```

## 性能优化

- 使用Redis缓存常见查询
- 异步处理文档上传
- 连接池管理
- 向量索引优化

## 安全建议

- 使用HTTPS
- 配置CORS
- 限制API访问频率
- 定期更新依赖

