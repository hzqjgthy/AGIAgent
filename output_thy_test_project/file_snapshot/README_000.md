# 智能客服系统

一个基于RAG和GraphR技术的企业级全栈智能客服系统，支持文档问答、知识图谱查询和实时对话。

## 项目特性

### 核心功能
- 🤖 **智能对话**：基于RAG的文档问答系统
- 🧠 **知识图谱**：GraphRAG实体关系推理
- 📄 **文档管理**：支持PDF、TXT、MD、DOCX上传与处理
- 💬 **多轮对话**：完整的对话历史管理
- 🎨 **美观界面**：现代化React + Ant Design前端
- 🐳 **容器化部署**：完整的Docker Compose配置

### 技术亮点
- **RAG系统**：文档向量化 + 语义检索
- **GraphRAG**：实体提取 + 知识图谱推理
- **混合检索**：向量检索 + 图谱推理结合
- **流式响应**：实时消息推送
- **全栈架构**：FastAPI + React + PostgreSQL
- **微服务部署**：Docker容器编排

## 技术栈

### 后端
- Python 3.12
- FastAPI - Web框架
- LangChain - LLM应用框架
- LlamaIndex - RAG框架
- ChromaDB - 向量数据库
- Neo4j - 图数据库
- PostgreSQL - 关系型数据库
- OpenAI API / 本地LLM

### 前端
- React 18 + TypeScript
- Ant Design - UI组件库
- TailwindCSS - 样式框架
- Axios - HTTP客户端
- React Router - 路由管理

### DevOps
- Docker + Docker Compose
- Nginx - 反向代理

## 项目结构

```
intelligent-cs-system/
├── backend/                 # 后端服务
│   ├── app/
│   │   ├── api/            # API路由
│   │   ├── core/           # 核心配置
│   │   ├── models/         # 数据模型
│   │   ├── services/       # 业务逻辑
│   │   │   ├── rag/        # RAG服务
│   │   │   ├── graphrag/   # GraphRAG服务
│   │   │   └── llm/        # LLM服务
│   │   └── db/             # 数据库
│   ├── tests/              # 测试
│   ├── main.py             # 应用入口
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                # 前端应用
│   ├── src/
│   │   ├── components/      # 组件
│   │   ├── pages/           # 页面
│   │   ├── services/        # API服务
│   │   ├── App.tsx
│   │   └── index.tsx
│   ├── public/
│   ├── Dockerfile
│   └── package.json
├── docker-compose.yml       # Docker编排
├── .env.example            # 环境变量示例
└── README.md               # 项目文档
```

## 快速开始

### 前置要求
- Docker & Docker Compose
- OpenAI API Key（或其他LLM API）

### 1. 克隆项目
```bash
git clone <repository-url>
cd intelligent-cs-system
```

### 2. 配置环境变量
```bash
cp .env.example .env
# 编辑.env文件，填入你的API密钥
```

### 3. 启动服务
```bash
# 构建并启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f backend
```

### 4. 访问应用
- 前端界面: http://localhost
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs
- Neo4j浏览器: http://localhost:7474

## 使用指南

### 1. 上传文档
1. 访问"文档管理"页面
2. 点击"上传文档"按钮
3. 选择PDF、TXT、MD或DOCX文件
4. 系统自动处理文档并向量化

### 2. 开始对话
1. 访问首页"智能对话"
2. 输入您的问题
3. 选择使用RAG和/或GraphRAG
4. 获取智能回复和相关来源

### 3. 查看知识图谱
访问Neo4j浏览器查看构建的知识图谱

## 配置说明

### RAG配置
- `CHUNK_SIZE`: 文本分块大小（默认512）
- `CHUNK_OVERLAP`: 分块重叠（默认50）
- `TOP_K_RETRIEVAL`: 检索文档数量（默认5）

### LLM配置
- `OPENAI_API_KEY`: OpenAI API密钥
- `OPENAI_API_BASE`: API基础URL
- `OPENAI_MODEL`: 使用的模型（gpt-4）

### 数据库配置
- PostgreSQL: 端口5432
- ChromaDB: 端口8001
- Neo4j: 端口7687

## 测试

### 后端测试
```bash
# 进入后端容器
docker-compose exec backend bash

# 运行测试
pytest tests/ -v
```

### 手动测试
1. 上传测试文档
2. 进行文档问答
3. 查看对话历史
4. 验证知识图谱

## 开发指南

### 本地开发

#### 后端开发
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

#### 前端开发
```bash
cd frontend
npm install
npm start
```

### 添加新功能
1. 后端：在`app/api/`添加路由
2. 前端：在`src/pages/`添加页面
3. 服务：在`app/services/`添加业务逻辑

## 部署

### 生产环境部署
1. 修改`.env`配置
2. 设置强密码
3. 使用真实域名
4. 配置HTTPS
5. 调整资源限制

### 扩展性
- 支持水平扩展后端服务
- 可添加负载均衡
- 支持分布式向量数据库

## 常见问题

### Q: 如何使用本地LLM？
A: 修改`OPENAI_API_BASE`为本地模型服务地址

### Q: 支持哪些文档格式？
A: PDF、TXT、MD、DOCX

### Q: 如何备份数据？
A: Docker volumes数据存储在`./data`目录

### Q: 性能优化建议？
A: 

- 增加ChromaDB内存
- 使用GPU加速
- 优化检索参数

## 贡献指南

欢迎提交Issue和Pull Request！

## 许可证

MIT License

## 联系方式

- 项目主页: [GitHub Repository]
- 问题反馈: [Issues]

---

**注意**: 首次启动需要下载多个Docker镜像，可能需要较长时间。请确保网络连接稳定。

