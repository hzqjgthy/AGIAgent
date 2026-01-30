# 智能客服系统 - Intelligent Customer Service System

一个基于RAG和GraphRAG的全栈智能客服系统，整合了向量检索和知识图谱技术，提供更智能、更精准的问答服务。

## 🎯 项目特性

### 核心功能
- **智能对话**：基于LLM的自然语言交互，支持多轮对话
- **RAG检索增强**：向量检索文档库，提供准确的知识参考
- **GraphRAG图谱推理**：知识图谱实体关系推理，提供深层关联信息
- **知识库管理**：支持多知识库、文档上传、自动分块向量化
- **图谱可视化**：交互式知识图谱展示，实体关系一目了然
- **用户权限管理**：基于角色的访问控制（普通用户/管理员）
- **管理后台**：系统监控、用户管理、对话管理、日志查看

### 技术亮点
- **全栈架构**：React + Vite + Ant Design（前端）+ FastAPI（后端）
- **容器化部署**：Docker Compose一键部署所有服务
- **向量数据库**：Chroma向量存储，支持语义检索
- **图数据库**：Neo4j存储知识图谱，支持复杂查询
- **缓存优化**：Redis缓存热点数据，提升响应速度
- **流式响应**：实时流式输出AI回复，提升用户体验

## 🏗️ 系统架构

```
智能客服系统
├── 前端
│   ├── React 18
│   ├── Vite 5
│   ├── Ant Design 5
│   └── Axios
├── 后端
│   ├── FastAPI
│   ├── LangChain
│   ├── SQLAlchemy
│   ├── Chroma
│   └── Neo4j
└── 基础设施
    ├── PostgreSQL
    ├── Redis
    ├── Neo4j
    └── Chroma
```

## 📦 服务说明

| 服务 | 端口 | 说明 |
|------|------|------|
| frontend | 80 | React前端界面 |
| backend | 8000 | FastAPI后端服务 |
| postgres | 5432 | PostgreSQL数据库 |
| redis | 6379 | Redis缓存 |
| neo4j | 7474/7687 | Neo4j图数据库 |
| chroma | 8000 | Chroma向量数据库 |

## 🚀 快速开始

### 前置要求
- Docker 20.10+
- Docker Compose 2.0+
- 8GB+ 内存
- 20GB+ 磁盘空间

### 一键启动

```bash
# 克隆项目
git clone <repository-url>
cd intelligent-customer-service

# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f backend

# 访问系统
# 前端: http://localhost
# 后端API: http://localhost:8000
# API文档: http://localhost:8000/docs
```

### 初始化数据

系统启动后会自动：
1. 创建数据库表
2. 初始化管理员账户（admin/admin123）
3. 启动向量数据库和图数据库

### 默认账户

- 管理员：`admin` / `admin123`
- 普通用户：请自行注册

## 📖 使用指南

### 1. 登录系统

访问 `http://localhost`，使用管理员账户登录。

### 2. 创建知识库

1. 进入"知识库"页面
2. 点击"新建知识库"
3. 输入知识库名称和描述
4. 上传文档（支持PDF、TXT、DOCX）

### 3. 开始对话

1. 进入"智能对话"页面
2. 输入问题
3. 开启/关闭RAG和GraphRAG
4. 查看AI回复和来源引用

### 4. 知识图谱

1. 进入"知识图谱"页面
2. 搜索实体
3. 点击节点查看详情
4. 探索实体关系

### 5. 管理后台

管理员可以：
- 查看系统统计
- 管理用户账户
- 监控对话记录
- 查看系统日志

## 🧪 测试

```bash
# 运行完整测试套件
docker-compose exec backend python tests/test_all.py

# 或使用pytest
docker-compose exec backend pytest tests/ -v
```

测试覆盖：
- ✅ 用户认证（注册、登录）
- ✅ 知识库管理（创建、上传、检索）
- ✅ 智能对话（创建对话、发送消息）
- ✅ 知识图谱（统计、搜索）
- ✅ 管理功能（系统统计、用户管理）

## 🔧 配置说明

### 环境变量

编辑 `backend/.env`：

```env
# 数据库
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/intelligent_cs

# Redis
REDIS_URL=redis://redis:6379/0

# Neo4j
NEO4J_URI=bolt://neo4j:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=neo4j123

# Chroma
CHROMA_HOST=chroma
CHROMA_PORT=8000

# OpenAI（或其他LLM）
OPENAI_API_KEY=your-api-key-here
OPENAI_BASE_URL=https://api.openai.com/v1
MODEL_NAME=gpt-3.5-turbo

# JWT
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### RAG配置

```env
# 文档分块
CHUNK_SIZE=512
CHUNK_OVERLAP=50

# 检索参数
TOP_K_RETRIEVAL=5
SIMILARITY_THRESHOLD=0.7
```

### GraphRAG配置

```env
# 图谱构建
ENTITY_EXTRACTION_THRESHOLD=0.7
RELATION_EXTRACTION_THRESHOLD=0.6
```

## 📂 项目结构

```
intelligent-customer-service/
├── backend/               # 后端代码
│   ├── api/              # API路由
│   ├── models/           # 数据模型
│   ├── schemas/          # Pydantic模型
│   ├── services/         # 业务逻辑
│   ├── config.py         # 配置管理
│   ├── database.py       # 数据库连接
│   ├── main.py           # FastAPI应用入口
│   ├── requirements.txt  # Python依赖
│   └── Dockerfile        # 后端镜像
├── frontend/             # 前端代码
│   ├── src/
│   │   ├── pages/        # 页面组件
│   │   ├── services/     # API服务
│   │   ├── utils/        # 工具函数
│   │   ├── App.jsx       # 应用入口
│   │   └── main.jsx      # React入口
│   ├── package.json      # Node依赖
│   ├── vite.config.js    # Vite配置
│   ├── nginx.conf        # Nginx配置
│   └── Dockerfile        # 前端镜像
├── tests/                # 测试代码
│   └── test_all.py       # 完整测试套件
├── data/                 # 数据持久化
│   ├── postgres/
│   ├── redis/
│   ├── neo4j/
│   └── chroma/
├── docker-compose.yml    # 容器编排
├── plan.md               # 开发计划
└── README.md             # 项目文档
```

## 🎨 功能截图

### 智能对话
- 多轮对话交互
- RAG来源引用
- GraphRAG图谱路径
- 实时流式回复

### 知识库管理
- 多知识库支持
- 拖拽上传文档
- 自动分块向量化
- 文档列表管理

### 知识图谱
- 可视化图谱展示
- 实体搜索
- 关系探索
- 详情查看

### 管理后台
- 系统统计仪表板
- 用户权限管理
- 对话记录查看
- 系统日志监控

## 🔐 安全说明

1. **默认密码**：生产环境请立即修改默认密码
2. **API密钥**：妥善保管OpenAI API密钥
3. **数据备份**：定期备份PostgreSQL和Neo4j数据
4. **HTTPS**：生产环境建议配置SSL证书
5. **防火墙**：限制数据库端口外部访问

## 🐛 常见问题

### 1. 服务启动失败

```bash
# 查看日志
docker-compose logs backend

# 重新构建
docker-compose up -d --build
```

### 2. 内存不足

```bash
# 限制Docker内存使用
# 或减少向量数据库的维度
```

### 3. Neo4j连接失败

```bash
# 检查Neo4j容器状态
docker-compose logs neo4j

# 等待Neo4j完全启动（约30秒）
```

### 4. 前端无法连接后端

```bash
# 检查nginx配置
# 确保后端服务正常运行
docker-compose ps
```

## 📊 性能优化

1. **向量检索**：调整`TOP_K_RETRIEVAL`平衡精度和速度
2. **缓存策略**：使用Redis缓存常见问题答案
3. **批处理**：文档上传时批量处理
4. **异步任务**：耗时操作使用Celery异步执行
5. **CDN加速**：静态资源使用CDN分发

## 🔄 更新日志

### v1.0.0 (2025-01-23)
- ✅ 完成全栈架构搭建
- ✅ 实现RAG检索增强
- ✅ 实现GraphRAG图谱推理
- ✅ 完成容器化部署
- ✅ 编写完整测试套件
- ✅ 编写详细文档

## 📄 许可证

MIT License

## 👥 贡献

欢迎提交Issue和Pull Request！

## 📞 联系方式

- 项目地址：[GitHub Repository]
- 问题反馈：[Issue Tracker]

---

**注意**：本项目为教学演示项目，生产环境使用请进行安全加固和性能优化。

