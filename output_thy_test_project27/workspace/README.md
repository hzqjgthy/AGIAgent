# 智能客服系统

基于RAG和GraphRAG技术的全栈智能客服系统，提供精准的问答服务和知识库管理功能。

## 🌟 项目特性

- **双引擎检索**: 结合向量检索(RAG)和知识图谱检索(GraphRAG)
- **全栈架构**: React前端 + FastAPI后端
- **美观界面**: 现代化的聊天界面，支持实时对话
- **知识库管理**: 支持文档上传、向量化和图谱构建
- **Docker部署**: 一键容器化部署
- **完整测试**: 包含全面的单元测试和集成测试

## 📋 技术栈

### 前端
- React 18
- Bootstrap 5
- Axios
- 现代化UI设计

### 后端
- FastAPI (Python 3.12)
- LangChain
- ChromaDB (向量数据库)
- NetworkX (知识图谱)
- Pydantic

### 部署
- Docker & Docker Compose
- Nginx (反向代理)

## 🚀 快速开始

### 方式1: Docker部署（推荐）

```bash
# 克隆项目
git clone <项目地址>
cd intelligent-customer-service

# 启动服务
docker-compose up -d

# 初始化知识库
docker-compose exec backend python init_data.py

# 访问前端
http://localhost
```

### 方式2: 本地开发

#### 后端启动

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 初始化数据
python init_data.py

# 启动服务
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端启动

```bash
cd frontend

# 使用任何HTTP服务器
python -m http.server 3000

# 或使用nginx
docker run -p 80:80 -v $(pwd):/usr/share/nginx/html nginx:alpine
```

## 📖 API文档

启动后端服务后，访问：
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### 主要API端点

#### 健康检查
```http
GET /health
```

#### 智能问答
```http
POST /api/v1/chat
Content-Type: application/json

{
  "query": "什么是RAG技术？",
  "use_graph": true
}
```

#### 添加知识
```http
POST /api/v1/knowledge/add
Content-Type: application/json

{
  "text": "知识内容",
  "metadata": {
    "source": "文档来源"
  }
}
```

#### 上传文档
```http
POST /api/v1/documents/upload
Content-Type: multipart/form-data

file: <文档文件>
```

#### 获取统计信息
```http
GET /api/v1/stats
```

## 🧪 运行测试

```bash
# 后端测试
cd tests
pytest test_backend.py -v

# 使用pytest运行所有测试
pytest -v

# 运行特定测试类
pytest test_backend.py::TestChatAPI -v
```

## 📁 项目结构

```
intelligent-customer-service/
├── backend/                 # 后端服务
│   ├── core/               # 核心引擎
│   │   ├── rag_engine.py  # RAG检索引擎
│   │   └── graph_rag_engine.py  # GraphRAG引擎
│   ├── main.py            # FastAPI主应用
│   ├── config.py          # 配置管理
│   ├── models.py          # 数据模型
│   ├── init_data.py       # 数据初始化脚本
│   ├── requirements.txt   # Python依赖
│   └── Dockerfile        # Docker配置
├── frontend/              # 前端应用
│   └── index.html        # 主界面
├── knowledge_base/        # 知识库数据
│   └── sample_data.py    # 示例数据
├── tests/                # 测试文件
│   └── test_backend.py  # 后端测试
├── docker/               # Docker配置
│   └── nginx.conf       # Nginx配置
├── data/                # 数据目录（运行时生成）
├── docker-compose.yml   # Docker编排
├── README.md           # 项目文档
└── plan.md            # 开发计划
```

## 💡 核心功能

### 1. RAG检索引擎
- 文档向量化存储
- 语义相似度检索
- 上下文增强生成

### 2. GraphRAG图增强
- 知识图谱构建
- 实体关系提取
- 图遍历检索
- 混合检索策略

### 3. 智能问答
- 多轮对话支持
- 来源追溯
- 实时响应
- 美观的聊天界面

### 4. 知识库管理
- 文档上传
- 批量导入
- 自动向量化
- 知识图谱构建

## 🔧 配置说明

### 后端配置 (backend/config.py)

```python
# API配置
API_PREFIX = "/api/v1"

# 数据库配置
CHROMA_PERSIST_DIR = "./data/chroma"
GRAPH_PERSIST_DIR = "./data/graph"

# 文件上传配置
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_EXTENSIONS = [".pdf", ".txt", ".md", ".docx"]
```

### Docker配置

- 后端端口: 8000
- 前端端口: 80
- 网络: app-network

## 📊 系统架构

```
用户界面 (React)
    ↓
API网关 (Nginx)
    ↓
后端服务 (FastAPI)
    ├─→ RAG引擎 (ChromaDB)
    │   ├─ 向量检索
    │   └─ 语义匹配
    └─→ GraphRAG引擎 (NetworkX)
        ├─ 知识图谱
        ├─ 实体关系
        └─ 图遍历
```

## 🎯 使用场景

- **智能客服**: 自动回答客户问题
- **文档问答**: 快速检索文档信息
- **知识管理**: 企业知识库管理
- **技术支持**: 技术问题解答
- **教育培训**: 智能学习助手

## 📝 示例对话

```
用户: 什么是RAG技术？

系统: 根据知识库，关于您的问题【什么是RAG技术？】，我找到了以下相关信息：

【向量检索结果】
1. RAG（Retrieval-Augmented Generation）是一种结合了检索和生成的AI技术。

【图增强检索结果】
1. RAG技术属于AI技术领域，使用大语言模型生成内容。

希望这些信息对您有帮助！
```

## 🔒 安全说明

- 所有API请求都经过验证
- 支持CORS跨域访问
- 文件上传大小限制
- 敏感信息保护

## 🚀 性能优化

- 向量检索优化
- 图遍历算法优化
- 缓存机制
- 异步处理

## 📈 监控统计

系统提供实时统计信息：
- RAG文档数量
- 知识图谱节点数
- 关系边数
- 实体数量

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

## 👨‍💻 作者

智能客服开发团队

## 📞 联系方式

- 项目主页: [GitHub地址]
- 问题反馈: [Issue页面]

---

**注意**: 首次运行请执行数据初始化脚本以加载示例知识库数据。

**版本**: v1.0.0  
**更新日期**: 2025-01-26

