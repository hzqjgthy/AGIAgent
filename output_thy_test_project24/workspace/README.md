# 🤖 智能客服系统 - 基于RAG和GraphRAG的新一代企业级客服解决方案

[![Docker](https://img.shields.io/badge/docker-%230db7ed.svg?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://reactjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Neo4j](https://img.shields.io/badge/Neo4j-008CC1?style=for-the-badge&logo=neo4j&logoColor=white)](https://neo4j.com/)

---

## 📋 项目概述

这是一个功能完整的企业级智能客服系统，融合了 **RAG（检索增强生成）** 和 **GraphRAG（知识图谱增强生成）** 技术，提供更智能、更准确的客服体验。

### 核心特性

✨ **双重检索引擎**
- 向量检索（RAG）：基于语义相似度的文档检索
- 图谱检索（GraphRAG）：基于知识图谱的实体关系推理

🎯 **智能问答**
- 多轮对话管理
- 上下文理解
- 意图识别
- 对话总结

📚 **知识库管理**
- 支持多种文档格式（PDF、DOCX、TXT、MD）
- 自动文档分块和向量化
- 知识图谱自动构建

🕸️ **知识图谱**
- 实体和关系自动提取
- 可视化图谱展示
- 多跳关系推理

🐳 **容器化部署**
- 完整的 Docker Compose 编排
- 一键启动所有服务
- 生产环境就绪

---

## 🏗️ 技术架构

### 前端技术栈
- **框架**: 原生 JavaScript + HTML5 + CSS3
- **UI设计**: 现代化渐变设计，响应式布局
- **交互**: 实时消息、打字动画、模态框

### 后端技术栈
- **Web框架**: FastAPI 0.104+
- **AI引擎**: 
  - OpenAI GPT-4（LLM）
  - Sentence Transformers（本地嵌入模型）
  - LangChain（AI应用框架）
- **向量数据库**: ChromaDB
- **图数据库**: Neo4j 5.x
- **关系数据库**: PostgreSQL 15
- **缓存**: Redis 7
- **异步任务**: Celery + Redis

### 基础设施
- **容器化**: Docker + Docker Compose
- **反向代理**: Nginx
- **监控**: 日志记录、健康检查

---

## 📁 项目结构

```
.
├── backend/                    # 后端服务
│   ├── app/
│   │   ├── api/               # API路由
│   │   │   ├── routes/       # 路由模块
│   │   │   │   ├── chat.py           # 聊天接口
│   │   │   │   ├── knowledge_base.py # 知识库管理
│   │   │   │   └── graph.py          # 图谱管理
│   │   ├── core/              # 核心配置
│   │   │   └── config.py     # 配置管理
│   │   ├── db/                # 数据库
│   │   │   └── database.py   # 数据库连接
│   │   ├── models/            # 数据模型
│   │   │   └── models.py     # ORM模型
│   │   ├── services/          # 业务服务
│   │   │   ├── rag/          # RAG服务
│   │   │   │   └── rag_service.py
│   │   │   ├── graph/        # GraphRAG服务
│   │   │   │   └── graphrag_service.py
│   │   │   └── llm/          # LLM服务
│   │   │       └── llm_service.py
│   │   └── main.py           # 应用入口
│   ├── tests/                 # 测试代码
│   │   └── test_rag.py       # RAG测试
│   └── requirements.txt       # Python依赖
│
├── frontend/                   # 前端服务
│   └── index.html            # 单文件应用
│
├── docker/                     # Docker配置
│   ├── docker-compose.yml     # 服务编排
│   ├── Dockerfile.backend     # 后端镜像
│   ├── Dockerfile.frontend    # 前端镜像
│   └── nginx.conf            # Nginx配置
│
├── .env.example               # 环境变量模板
├── start.sh                   # 启动脚本
├── plan.md                    # 项目规划文档
└── README.md                  # 本文件
```

---

## 🚀 快速开始

### 前置要求

- Docker 20.10+
- Docker Compose 2.0+
- OpenAI API Key（用于LLM功能）

### 一键启动

1. **克隆项目**
```bash
git clone <repository-url>
cd <project-directory>
```

2. **配置环境变量**
```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 OPENAI_API_KEY
```

3. **启动所有服务**
```bash
./start.sh
```

或者手动执行：
```bash
docker-compose -f docker/docker-compose.yml up -d --build
```

4. **访问系统**
- 前端界面: http://localhost
- 后端API文档: http://localhost:8000/docs
- Neo4j控制台: http://localhost:7474

---

## 📖 功能使用指南

### 1. 智能对话

访问前端界面后，可以直接开始对话：
- 输入问题，系统会自动检索知识库并生成回答
- 支持多轮对话，保持上下文
- 可切换RAG和GraphRAG检索模式

### 2. 上传文档

1. 点击左侧"上传文档"按钮
2. 选择文件（支持PDF、DOCX、TXT、MD）
3. 选择目标知识库
4. 系统自动：

   - 解析文档内容
   - 文本分块
   - 向量化存储
   - 构建知识图谱

### 3. 查看知识图谱

点击"知识图谱"按钮，查看：
- 实体数量
- 关系数量
- 图谱统计信息

### 4. API调用

所有API都有自动生成的文档，访问 http://localhost:8000/docs

示例：
```python
import requests

# 发送消息
response = requests.post('http://localhost:8000/api/chat/message', json={
    'conversation_id': 1,
    'content': '你好，介绍一下这个系统',
    'use_rag': True,
    'use_graph': True
})

print(response.json())
```

---

## 🧪 测试

### 运行测试套件

```bash
# 进入后端容器
docker-compose -f docker/docker-compose.yml exec backend bash

# 运行测试
pytest backend/tests/ -v
```

### 测试覆盖

- ✅ RAG服务单元测试
- ✅ 向量检索测试
- ✅ 文档管理测试
- ✅ API集成测试

---

## 🔧 配置说明

### 环境变量

关键配置项（在 `.env` 文件中）：

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `OPENAI_API_KEY` | OpenAI API密钥（必需） | - |
| `DATABASE_URL` | PostgreSQL连接串 | postgresql://... |
| `NEO4J_URI` | Neo4j连接地址 | bolt://neo4j:7687 |
| `CHUNK_SIZE` | 文档分块大小 | 512 |
| `TOP_K_RESULTS` | 检索返回数量 | 5 |

### RAG参数调整

```python
# backend/app/core/config.py

# 文档分块
CHUNK_SIZE = 512          # 每块大小
CHUNK_OVERLAP = 50        # 重叠字符数

# 检索参数
TOP_K_RESULTS = 5         # 返回top-k结果
```

---

## 📊 系统架构图

```
┌─────────────────────────────────────────────────────────┐
│                        用户界面                          │
│           (React + TailwindCSS + 现代化设计)              │
└────────────────────┬────────────────────────────────────┘
                     │ HTTP/WebSocket
┌────────────────────▼────────────────────────────────────┐
│                     Nginx 反向代理                       │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
┌───────▼──────┐ ┌──▼─────────┐ ┌─▼──────────┐
│  FastAPI     │ │  前端静态   │ │  WebSocket │
│  后端服务     │ │    文件     │ │    服务     │
└───────┬──────┘ └────────────┘ └────────────┘
        │
┌───────┼────────────────────────────────────────┐
│       │                                        │
│  ┌────▼─────┐  ┌──────────┐  ┌────────────┐  │
│  │   RAG    │  │ GraphRAG │  │    LLM     │  │
│  │  服务    │  │   服务   │  │   服务     │  │
│  └────┬─────┘  └────┬─────┘  └─────┬──────┘  │
│       │             │              │          │
│  ┌────▼─────┐  ┌───▼──────┐  ┌────▼──────┐  │
│  │ ChromaDB │  │  Neo4j   │  │  OpenAI   │  │
│  │ 向量数据库│  │ 图数据库  │  │   API    │  │
│  └──────────┘  └──────────┘  └───────────┘  │
│                                            │
│  ┌────────────┐  ┌──────────┐  ┌────────┐  │
│  │ PostgreSQL │  │  Redis   │  │ Celery │  │
│  │ 关系数据库  │  │   缓存   │  │ 异步任务│  │
│  └────────────┘  └──────────┘  └────────┘  │
└─────────────────────────────────────────────┘
```

---

## 🔍 RAG + GraphRAG 工作流程

### 1. 用户提问
```
用户：什么是GraphRAG？
```

### 2. 检索阶段
**RAG检索**（向量相似度）：

- 查询向量化
- ChromaDB相似度搜索
- 返回Top-K相关文档片段

**GraphRAG检索**（图谱推理）：
- 提取查询中的实体关键词
- Neo4j图数据库多跳查询
- 返回相关实体和关系

### 3. 生成阶段
- 组合RAG和GraphRAG上下文
- 构建增强Prompt
- LLM生成回答

### 4. 响应输出
```json
{
  "content": "GraphRAG是知识图谱增强的检索生成技术...",
  "sources": [
    {"type": "document", "content": "...", "score": 0.95},
    {"type": "entity", "name": "GraphRAG", "relations": [...]}
  ]
}
```

---

## 🛠️ 常见问题

### Q1: OpenAI API Key 从哪里获取？
访问 https://platform.openai.com/api-keys 创建API密钥

### Q2: 如何使用本地模型？
修改 `llm_service.py`，替换 OpenAI API 为本地模型（如 Ollama）

### Q3: Docker容器无法启动？
```bash
# 查看日志
docker-compose -f docker/docker-compose.yml logs

# 重启服务
docker-compose -f docker/docker-compose.yml restart
```

### Q4: 如何添加新的知识库？
通过API或前端界面上传文档到指定知识库

---

## 📈 性能优化

### 向量检索优化
- 调整 `CHUNK_SIZE` 和 `CHUNK_OVERLAP`
- 使用更强大的嵌入模型
- 增加向量数据库索引

### 图谱查询优化
- 为常用查询添加Neo4j索引
- 调整查询深度参数
- 使用图谱缓存

### 系统扩展
- 水平扩展FastAPI实例
- 使用Redis集群
- 配置Neo4j集群

---

## 🤝 贡献指南

欢迎贡献代码、报告问题或提出建议！

1. Fork项目
2. 创建特性分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

---

## 📄 许可证

MIT License

---

## 👥 作者

智能客服系统开发团队

---

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) - 现代化的Python Web框架
- [LangChain](https://langchain.com/) - 强大的LLM应用框架
- [ChromaDB](https://www.trychroma.com/) - 开源向量数据库
- [Neo4j](https://neo4j.com/) - 图数据库领导者
- [OpenAI](https://openai.com/) - GPT模型提供方

---

## 📞 联系方式

- 问题反馈：提交Issue
- 邮件联系：support@example.com

---

**⭐ 如果这个项目对你有帮助，请给个Star！**

