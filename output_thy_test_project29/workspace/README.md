# 🤖 智能客服系统

一个基于 **RAG** (检索增强生成) 和 **GraphRAG** (知识图谱增强生成) 技术的企业级智能客服解决方案。

## ✨ 核心特性

### 🎯 技术亮点
- **混合检索引擎**: 结合向量检索 (ChromaDB) 和知识图谱 (Neo4j) 实现精准答案生成
- **GraphRAG 技术**: 自动构建领域知识图谱，捕捉实体间复杂关系
- **流式响应**: 实时流式输出，提升用户体验
- **智能文档处理**: 支持 PDF、DOCX、TXT、MD 等多种格式的自动解析和索引
- **现代化界面**: 响应式设计，支持移动端和桌面端
- **Docker 部署**: 一键部署，开箱即用

### 📊 功能模块
- **智能对话**: 基于知识库的自然语言问答
- **知识库管理**: 文档上传、解析、索引、管理
- **数据看板**: 实时监控系统性能和使用情况
- **反馈系统**: 用户反馈收集，持续优化回答质量

## 🛠️ 技术栈

### 后端
- **框架**: FastAPI 0.109+ (高性能异步框架)
- **数据库**: PostgreSQL 15 (用户数据)、Neo4j 5.15 (知识图谱)、ChromaDB (向量存储)
- **缓存**: Redis 7
- **AI引擎**: OpenAI GPT-4 + LangChain
- **文档处理**: PyPDF2、python-docx、SentenceTransformers

### 前端
- **框架**: React 18 + TypeScript
- **路由**: React Router 6
- **UI库**: Tailwind CSS + Lucide Icons
- **状态管理**: Zustand
- **Markdown**: ReactMarkdown

## 📦 项目结构

```
.
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── api/               # API 路由
│   │   │   ├── chat.py        # 聊天接口
│   │   │   └── documents.py   # 文档管理接口
│   │   ├── core/              # 核心配置
│   │   │   └── config.py      # 配置管理
│   │   ├── models/            # 数据模型
│   │   │   └── database.py    # SQLAlchemy 模型
│   │   ├── services/          # 业务逻辑
│   │   │   ├── rag/           # RAG 检索引擎
│   │   │   │   └── retriever.py
│   │   │   ├── graphrag/      # GraphRAG 知识图谱
│   │   │   │   └── graph_builder.py
│   │   │   └── llm/           # LLM 聊天引擎
│   │   │       └── chat_engine.py
│   │   └── main.py            # 应用入口
│   ├── requirements.txt        # Python 依赖
│   └── Dockerfile             # Docker 配置
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── components/        # React 组件
│   │   │   └── Layout.tsx
│   │   ├── pages/            # 页面组件
│   │   │   ├── ChatPage.tsx
│   │   │   ├── DashboardPage.tsx
│   │   │   └── DocumentsPage.tsx
│   │   ├── services/         # API 服务
│   │   │   └── chatService.ts
│   │   ├── App.tsx           # 应用根组件
│   │   └── index.tsx         # 入口文件
│   ├── package.json          # Node 依赖
│   └── Dockerfile           # Docker 配置
├── docker-compose.yml         # Docker 编排配置
├── .env.example              # 环境变量模板
└── README.md                 # 项目文档
```

## 🚀 快速开始

### 前置要求
- Docker & Docker Compose
- OpenAI API Key

### 1. 克隆项目
```bash
git clone <repository-url>
cd customer-service-system
```

### 2. 配置环境变量
```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的 OpenAI API Key：
```env
OPENAI_API_KEY=your-openai-api-key-here
SECRET_KEY=your-secret-key-change-this-in-production
```

### 3. 启动服务 (Docker)
```bash
docker-compose up -d
```

服务启动后：
- **前端**: http://localhost:3000
- **后端 API**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs
- **Neo4j 浏览器**: http://localhost:7474 (用户名: neo4j, 密码: password)

### 4. 本地开发

#### 后端开发
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
# 配置 .env 文件
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端开发
```bash
cd frontend
npm install
npm start
```

## 📖 使用指南

### 1. 智能对话
- 访问首页，输入你的问题
- 系统会自动检索知识库并生成回答
- 支持多轮对话，上下文理解

### 2. 知识库管理
- 上传 PDF、DOCX、TXT、MD 文件
- 系统自动解析文档并构建索引
- 支持文档删除和重新索引

### 3. 数据看板
- 查看系统使用统计
- 监控 RAG 和 GraphRAG 性能
- 分析用户反馈数据

## 🔧 系统架构

### 混合检索流程
```
用户问题
    ↓
┌─────────────────────────────────────┐
│   向量检索 (ChromaDB)    │
│   - 语义相似度匹配                  │
│   - 使用 SentenceTransformers       │
└─────────────────────────────────────┘
    ↓
┌─────────────────────────────────────┐
│   知识图谱检索 (Neo4j)   │
│   - 实体关系遍历                   │
│   - 子图扩展                       │
└─────────────────────────────────────┘
    ↓
倒数排名融合 (RRF)
    ↓
上下文构建
    ↓
┌─────────────────────────────────────┐
│   LLM 生成 (GPT-4)                 │
│   - 流式响应                       │
│   - 引用来源标注                   │
└─────────────────────────────────────┘
```

## 🧪 测试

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

## 📝 API 文档

启动后端服务后，访问 http://localhost:8000/docs 查看完整的 API 文档。

### 核心 API

#### 聊天接口
- `POST /api/v1/chat/stream` - 流式聊天
- `POST /api/v1/chat/message` - 标准聊天
- `GET /api/v1/chat/conversations` - 获取对话列表
- `GET /api/v1/chat/analytics` - 获取统计数据

#### 文档管理
- `POST /api/v1/documents/upload` - 上传文档
- `GET /api/v1/documents/` - 文档列表
- `DELETE /api/v1/documents/{id}` - 删除文档

## 🔒 安全配置

生产环境部署时，请务必：
1. 修改 `SECRET_KEY` 为强密码
2. 配置 CORS 允许的域名
3. 使用环境变量管理敏感信息
4. 启用 HTTPS
5. 配置防火墙规则

## 🐳 Docker 部署说明

### 服务说明
- **postgres**: PostgreSQL 数据库，存储用户和对话数据
- **neo4j**: Neo4j 图数据库，存储知识图谱
- **redis**: Redis 缓存，提升性能
- **backend**: FastAPI 后端服务
- **frontend**: React 前端应用

### 常用命令
```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down

# 重启服务
docker-compose restart

# 清理数据（谨慎使用）
docker-compose down -v
```

## 📈 性能优化建议

1. **向量检索**: 使用 GPU 加速嵌入计算
2. **图谱查询**: 添加 Neo4j 索引优化查询速度
3. **缓存策略**: 启用 Redis 缓存常见查询
4. **数据库分片**: 大规模数据时考虑分库分表
5. **负载均衡**: 使用 Nginx 反向代理多实例

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

MIT License

## 🙋 常见问题

### Q: 如何更换 OpenAI 模型？
A: 在 `.env` 文件中修改 `OPENAI_MODEL` 参数，支持 gpt-3.5-turbo、gpt-4 等。

### Q: 知识图谱如何可视化？
A: 访问 http://localhost:7474，使用 Neo4j Browser 查看和交互图谱。

### Q: 如何添加新的文档类型？
A: 在 `backend/app/services/llm/document_processor.py` 中添加新的解析器。

### Q: 系统支持多少并发用户？
A: 默认配置可支持 100+ 并发用户，通过扩展 Docker 容器实例可进一步提升。

## 📞 联系方式

如有问题，请提交 Issue 或联系维护者。

