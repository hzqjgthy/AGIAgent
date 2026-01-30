# 智能客服系统 - Intelligent Customer Service System

<div align="center">

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Status](https://img.shields.io/badge/status-production--ready-brightgreen)

基于RAG和GraphRAG技术的企业级智能客服问答平台

[English](README_EN.md) | 简体中文

</div>

## ✨ 特性

### 🎯 核心功能
- **RAG检索增强生成** - 使用向量数据库进行语义检索，提供准确的上下文信息
- **GraphRAG知识图谱** - 基于Neo4j构建知识图谱，实现深层语义理解和关系推理
- **多模态文档处理** - 支持PDF、Word、Markdown、HTML等多种文档格式
- **流式对话** - 实时流式输出，提供流畅的对话体验
- **会话管理** - 完整的对话历史记录和管理

### 🛠️ 技术栈

#### 后端
- **FastAPI** - 高性能异步Web框架
- **PostgreSQL** - 主数据库
- **Milvus** - 向量数据库
- **Neo4j** - 图数据库
- **Redis** - 缓存和会话管理
- **LangChain** - LLM应用框架
- **OpenAI API** - 大语言模型

#### 前端
- **React 18** - 现代化UI框架
- **TypeScript** - 类型安全
- **Tailwind CSS** - 实用优先的CSS框架
- **Vite** - 快速构建工具
- **Axios** - HTTP客户端
- **Zustand** - 轻量级状态管理

#### 基础设施
- **Docker** - 容器化部署
- **Docker Compose** - 多容器编排
- **Nginx** - 反向代理和静态文件服务

## 📦 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                         前端层 (React)                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ 用户界面  │  │ 对话管理  │  │ 知识库   │  │ 文档管理  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                        后端层 (FastAPI)                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ 认证模块  │  │ 聊天模块  │  │ 文档处理  │  │ RAG引擎  │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                           数据层                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │PostgreSQL│  │  Milvus  │  │  Neo4j   │  │  Redis   │   │
│  │   主库   │  │ 向量数据库│  │ 图数据库  │  │  缓存    │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 快速开始

### 前置要求
- Docker 20.10+
- Docker Compose 2.0+
- OpenAI API Key

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/yourusername/customer-service-system.git
cd customer-service-system
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑.env文件，设置你的OpenAI API Key
```

3. **启动所有服务**
```bash
docker-compose up -d
```

4. **访问应用**
- 前端界面: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs
- Neo4j浏览器: http://localhost:7474

### 默认账号
- 用户名: `admin`
- 密码: `admin123`

## 📖 使用指南

### 创建知识库
1. 登录系统后，进入"知识库管理"
2. 点击"创建知识库"按钮
3. 输入知识库名称和描述
4. 创建成功后可以上传文档

### 上传文档
1. 进入知识库详情页
2. 点击"上传文档"
3. 选择支持的文件格式（PDF、TXT、MD、DOCX、HTML）
4. 系统会自动处理文档并建立索引

### 开始对话
1. 选择要使用的知识库
2. 启用/禁用RAG或GraphRAG功能
3. 输入问题开始对话
4. 系统会根据知识库内容提供准确答案

## 🧪 测试

### 后端测试
```bash
# 进入后端容器
docker-compose exec backend bash

# 运行所有测试
pytest tests/ -v

# 运行特定测试
pytest tests/test_api.py -v

# 生成测试覆盖率报告
pytest --cov=app tests/ --cov-report=html
```

### 前端测试
```bash
# 进入前端容器
docker-compose exec frontend bash

# 运行单元测试
npm test

# 运行E2E测试
npm run test:e2e
```

## 🔧 配置说明

### 后端配置
主要配置文件: `backend/app/config.py`

```python
# 数据库配置
DATABASE_URL = "postgresql://user:password@localhost/dbname"

# Milvus配置
MILVUS_HOST = "localhost"
MILVUS_PORT = 19530

# Neo4j配置
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "password"

# OpenAI配置
OPENAI_API_KEY = "your-api-key"
MODEL_NAME = "gpt-4"
```

### 前端配置
主要配置文件: `frontend/src/services/api.ts`

```typescript
const api = axios.create({
  baseURL: '/api',  // 通过nginx代理到后端
  headers: {
    'Content-Type': 'application/json',
  },
})
```

## 📊 性能优化

### 向量检索优化
- Milvus IVF索引：平衡查询速度和准确度
- HNSW索引：提供最快的查询速度
- 动态调整检索参数（top_k, score_threshold）

### 图查询优化
- Neo4j索引优化
- Cypher查询优化
- 缓存常用查询结果

### 前端性能优化
- 代码分割和懒加载
- 虚拟滚动处理大量消息
- React.memo优化组件渲染
- Service Worker缓存静态资源

## 🔒 安全说明

### 已实现的安全措施
- JWT身份认证
- 密码哈希存储
- CORS跨域配置
- SQL注入防护
- XSS攻击防护
- 文件上传安全检查

### 生产环境建议
- 修改所有默认密码
- 启用HTTPS
- 配置防火墙规则
- 定期更新依赖
- 启用日志审计
- 实施速率限制

## 🤝 贡献指南

我们欢迎所有形式的贡献！

1. Fork项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启Pull Request

## 📝 许可证

本项目采用MIT许可证 - 详见 [LICENSE](LICENSE) 文件

## 📮 联系方式

- 项目主页: [https://github.com/yourusername/customer-service-system](https://github.com/yourusername/customer-service-system)
- 问题反馈: [Issues](https://github.com/yourusername/customer-service-system/issues)
- 邮箱: your.email@example.com

## 🙏 致谢

感谢以下开源项目：
- [FastAPI](https://fastapi.tiangolo.com/)
- [React](https://react.dev/)
- [LangChain](https://langchain.com/)
- [Milvus](https://milvus.io/)
- [Neo4j](https://neo4j.com/)

---

<div align="center">

**如果这个项目对你有帮助，请给它一个⭐️**

Made with ❤️ by Your Team

</div>

