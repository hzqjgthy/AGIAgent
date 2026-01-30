# 🤖 智能客服系统 (Smart Customer Service)

基于RAG和GraphRAG的企业级智能客服系统，提供高质量的智能问答服务。

## ✨ 核心特性

### 🔍 智能检索
- **RAG (检索增强生成)**: 使用向量数据库进行语义检索
- **GraphRAG (图谱增强检索)**: 利用知识图谱进行关系推理
- **混合检索策略**: 结合向量和图谱检索，提升准确率
- **重排序算法**: 优化检索结果相关性

### 📚 知识管理
- 支持多种文档格式 (PDF, DOCX, TXT, MD)
- 智能文档分块和向量化
- 自动实体提取和关系抽取
- 知识图谱自动构建

### 💬 智能对话
- 多轮对话支持
- 上下文管理
- 流式输出
- 会话历史记录

### 🎨 现代界面
- 响应式设计
- 美观的UI组件
- 实时交互
- 数据可视化

## 🏗️ 技术架构

### 后端技术栈
- **FastAPI**: 高性能异步Web框架
- **LangChain**: RAG应用框架
- **ChromaDB**: 向量数据库
- **Neo4j**: 图数据库
- **OpenAI API**: 大语言模型
- **SQLAlchemy**: ORM框架

### 前端技术栈
- **React 18**: UI框架
- **Vite**: 构建工具
- **Axios**: HTTP客户端
- **CSS3**: 现代样式

### 基础设施
- **Docker**: 容器化部署
- **Docker Compose**: 服务编排
- **Redis**: 缓存服务
- **Neo4j**: 图数据库

## 📦 项目结构

```
smart-customer-service/
├── backend/                 # 后端代码
│   ├── api/                # API路由
│   │   ├── health.py       # 健康检查
│   │   ├── documents.py    # 文档管理
│   │   ├── chat.py         # 智能对话
│   │   └── knowledge_graph.py  # 知识图谱
│   ├── core/               # 核心模块
│   │   ├── rag/           # RAG模块
│   │   │   └── retriever.py    # 向量检索器
│   │   ├── graphrag/      # GraphRAG模块
│   │   │   ├── neo4j_manager.py    # Neo4j管理器
│   │   │   └── entity_extractor.py # 实体提取器
│   │   ├── llm/           # LLM模块
│   │   │   └── llm_manager.py     # LLM管理器
│   │   └── document_processor.py   # 文档处理器
│   ├── models/            # 数据模型
│   │   ├── document.py    # 文档模型
│   │   ├── conversation.py # 会话模型
│   │   └── message.py     # 消息模型
│   ├── database/          # 数据库配置
│   ├── tests/             # 测试代码
│   ├── config.py          # 配置文件
│   └── main.py           # 应用入口
├── frontend/              # 前端代码
│   ├── src/
│   │   ├── components/   # React组件
│   │   │   └── Layout.jsx
│   │   ├── pages/        # 页面组件
│   │   │   ├── ChatPage.jsx         # 聊天页面
│   │   │   ├── DocumentsPage.jsx    # 文档管理
│   │   │   └── KnowledgeGraphPage.jsx # 知识图谱
│   │   ├── services/     # API服务
│   │   │   └── api.js
│   │   ├── App.jsx       # 主应用
│   │   └── main.jsx      # 入口文件
│   ├── package.json
│   └── vite.config.js
├── docker/               # Docker配置
│   ├── docker-compose.yml
│   ├── Dockerfile.backend
│   └── Dockerfile.frontend
├── docs/                 # 文档
├── tests/                # 测试
├── .env.example          # 环境变量示例
└── README.md            # 项目说明
```

## 🚀 快速开始

### 方式一：使用Docker (推荐)

1. **克隆项目**
```bash
git clone <repository-url>
cd smart-customer-service
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑.env文件，设置OPENAI_API_KEY等配置
```

3. **启动所有服务**
```bash
cd docker
docker-compose up -d
```

4. **访问应用**
- 前端: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/api/docs
- Neo4j: http://localhost:7474

### 方式二：本地开发

#### 后端设置

1. **安装Python依赖**
```bash
cd backend
pip install -r requirements.txt
```

2. **启动Neo4j和Redis**
```bash
# 使用Docker启动依赖服务
docker run -d -p 7474:7474 -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/password \
  neo4j:5.15.0-community

docker run -d -p 6379:6379 redis:7-alpine
```

3. **配置环境变量**
```bash
cp ../.env.example ../.env
# 编辑.env文件
```

4. **启动后端**
```bash
python main.py
```

#### 前端设置

1. **安装Node.js依赖**
```bash
cd frontend
npm install
```

2. **启动前端**
```bash
npm run dev
```

## 📖 使用指南

### 1. 上传文档

访问文档管理页面，上传您的知识库文档（支持PDF、DOCX、TXT、MD格式）。

系统会自动：
- 解析文档内容
- 分块并向量化和
- 提取实体和关系
- 构建知识图谱

### 2. 智能对话

在聊天页面提问，系统会：
- 使用RAG检索相关文档
- 使用GraphRAG查找相关实体
- 结合上下文生成回复
- 显示来源信息

### 3. 知识图谱

在知识图谱页面可以：
- 查看实体和关系
- 搜索特定实体
- 查看图谱统计
- 可视化展示

## 🧪 测试

### 运行后端测试
```bash
cd backend
pytest tests/ -v
```

### 运行前端测试
```bash
cd frontend
npm test
```

## 🔧 配置说明

主要配置项在`backend/config.py`和`.env`文件中：

- **OPENAI_API_KEY**: OpenAI API密钥
- **NEO4J_URI**: Neo4j连接地址
- **CHUNK_SIZE**: 文档分块大小
- **TOP_K**: 检索返回数量

## 📊 API文档

启动后端后，访问 http://localhost:8000/api/docs 查看完整API文档。

主要API端点：
- `POST /api/chat/message`: 发送聊天消息
- `POST /api/documents/upload`: 上传文档
- `GET /api/documents/`: 获取文档列表
- `GET /api/graph/stats`: 获取图谱统计

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 🙏 致谢

- FastAPI
- LangChain
- React
- Neo4j
- ChromaDB

---

**开发团队**: 智能客服系统开发组  
**最后更新**: 2026-01-26
