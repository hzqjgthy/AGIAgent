# 🛠️ 开发指南 (Development Guide)

本文档提供了智能客服系统的详细开发指南，包括架构说明、开发环境搭建、代码规范和最佳实践。

## 📋 目录
- [系统架构](#系统架构)
- [开发环境搭建](#开发环境搭建)
- [核心模块说明](#核心模块说明)
- [API文档](#api文档)
- [开发规范](#开发规范)
- [测试指南](#测试指南)
- [部署指南](#部署指南)

## 🏗️ 系统架构

### 整体架构图

```
┌─────────────────────────────────────────────────────────────┐
│                         前端层 (Frontend)                     │
│  React + TypeScript + Ant Design + TailwindCSS              │
└─────────────────────┬───────────────────────────────────────┘
                      │ HTTP/HTTPS
                      │ WebSocket
┌─────────────────────┴───────────────────────────────────────┐
│                    API网关层 (Nginx)                         │
│  反向代理、负载均衡、静态资源服务、SSL终结                    │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────────┐
│                   应用层 (FastAPI Backend)                   │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐  │
│  │  认证模块  │  聊天模块  │ 文档管理  │ 知识图谱  │ 数据分析  │  │
│  └──────────┴──────────┴──────────┴──────────┴──────────┘  │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────────┐
│                    服务层 (Services)                         │
│  ┌────────────────┐            ┌────────────────┐           │
│  │  RAG Service   │            │ GraphRAG Service│          │
│  │  - 向量检索     │            │  - 实体提取      │          │
│  │  - 文档分块     │            │  - 关系推理      │          │
│  │  - 语义搜索     │            │  - 图谱查询      │          │
│  └────────────────┘            └────────────────┘           │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────┴───────────────────────────────────────┐
│                    数据层 (Data Layer)                       │
│  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐          │
│  │Chroma│  │Neo4j │  │  PG  │  │Redis │  │Qdrant│          │
│  │向量库 │  │图谱库 │  │关系库 │  │ 缓存 │  │搜索引擎│         │
│  └──────┘  └──────┘  └──────┘  └──────┘  └──────┘          │
└─────────────────────────────────────────────────────────────┘
```

### RAG工作流程

```
用户问题
    │
    ▼
┌──────────────┐
│  意图识别    │ → 确定问题类型
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  向量检索    │ → 从ChromaDB检索相似文档
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  文档重排序  │ → 对检索结果进行相关性排序
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  上下文构建  │ → 组装Prompt和上下文
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  LLM生成     │ → GPT-4生成答案
└──────┬───────┘
       │
       ▼
    答案输出
```

### GraphRAG工作流程

```
文本输入
    │
    ▼
┌──────────────┐
│  实体提取    │ → LLM提取关键实体
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  关系抽取    │ → 识别实体间关系
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  图谱构建    │ → 存储到Neo4j
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  图谱查询    │ → 查询相关子图
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  推理增强    │ → 基于图谱推理
└──────┬───────┘
       │
       ▼
    答案输出
```

## 💻 开发环境搭建

### 前置要求

- **Python**: 3.11+
- **Node.js**: 18+
- **Docker**: 20.10+
- **Docker Compose**: 2.0+
- **Git**: 最新版本

### 后端开发环境

```bash
# 1. 创建Python虚拟环境
cd backend
python -m venv venv

# 2. 激活虚拟环境
# macOS/Linux:
source venv/bin/activate
# Windows:
# venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
# 编辑.env文件，填入必要的配置

# 5. 初始化数据库
python -c "from app.models.database import init_db; init_db()"

# 6. 启动开发服务器
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 前端开发环境

```bash
# 1. 安装依赖
cd frontend
npm install

# 2. 配置环境变量
cp .env.example .env
# 编辑.env文件

# 3. 启动开发服务器
npm run dev

# 4. 构建生产版本
npm run build
```

### 数据库服务

```bash
# 启动所有数据库服务（仅开发环境）
docker-compose up -d postgres redis neo4j chroma

# 检查服务状态
docker-compose ps

# 查看日志
docker-compose logs -f [service_name]
```

## 🔧 核心模块说明

### 前端目录结构

```
frontend/src/
├── api/                 # API接口定义
│   ├── chat.ts         # 聊天相关API
│   ├── document.ts     # 文档管理API
│   ├── graph.ts        # 知识图谱API
│   └── analytics.ts    # 数据分析API
│
├── components/          # 通用组件
│   ├── Layout/         # 布局组件
│   ├── Chat/           # 聊天组件
│   └── Common/         # 通用组件
│
├── pages/              # 页面组件
│   ├── LoginPage.tsx   # 登录页
│   ├── ChatPage.tsx    # 聊天页
│   ├── DashboardPage.tsx # 仪表板
│   ├── DocumentsPage.tsx # 文档管理
│   ├── KnowledgeGraphPage.tsx # 知识图谱
│   └── AnalyticsPage.tsx # 数据分析
│
├── store/              # 状态管理
│   ├── chatStore.ts    # 聊天状态
│   ├── userStore.ts    # 用户状态
│   └── appStore.ts     # 应用状态
│
├── hooks/              # 自定义Hooks
│   ├── useChat.ts      # 聊天Hook
│   ├── useRAG.ts       # RAG Hook
│   └── useAuth.ts      # 认证Hook
│
├── utils/              # 工具函数
│   ├── request.ts      # HTTP请求封装
│   ├── format.ts       # 格式化工具
│   └── validate.ts     # 验证工具
│
├── types/              # TypeScript类型定义
│   ├── chat.ts         # 聊天类型
│   ├── document.ts     # 文档类型
│   └── common.ts       # 通用类型
│
└── styles/             # 样式文件
    ├── global.css      # 全局样式
    └── variables.css   # CSS变量
```

### 后端目录结构

```
backend/app/
├── api/                # API路由
│   ├── auth.py         # 认证接口
│   ├── chat.py         # 聊天接口
│   ├── documents.py    # 文档管理接口
│   ├── knowledge_graph.py # 知识图谱接口
│   └── analytics.py    # 数据分析接口
│
├── core/               # 核心配置
│   ├── config.py       # 配置管理
│   ├── security.py     # 安全配置
│   └── database.py     # 数据库配置
│
├── models/             # 数据模型
│   ├── database.py     # SQLAlchemy模型
│   ├── schemas.py      # Pydantic模式
│   └── enums.py        # 枚举类型
│
├── services/           # 业务服务
│   ├── rag/            # RAG服务
│   │   ├── rag_service.py
│   │   ├── retriever.py
│   │   └── embeddings.py
│   └── graphrag/       # GraphRAG服务
│       ├── graphrag_service.py
│       ├── entity_extractor.py
│       └── graph_builder.py
│
├── utils/              # 工具函数
│   ├── logger.py       # 日志工具
│   ├── cache.py        # 缓存工具
│   └── validator.py    # 验证工具
│
└── middleware/         # 中间件
    ├── auth.py         # 认证中间件
    ├── cors.py         # CORS中间件
    └── logging.py      # 日志中间件
```

## 📡 API文档

### 认证接口

#### 用户注册
```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "username": "string",
  "email": "string",
  "password": "string"
}
```

#### 用户登录
```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "username": "string",
  "password": "string"
}

Response:
{
  "access_token": "string",
  "token_type": "bearer",
  "user": {
    "username": "string",
    "role": "string",
    "permissions": ["string"]
  }
}
```

### 聊天接口

#### 发送消息
```http
POST /api/v1/chat/message
Authorization: Bearer {token}
Content-Type: application/json

{
  "message": "string",
  "session_id": "string (optional)",
  "use_rag": true,
  "use_graphrag": true,
  "conversation_history": []
}

Response:
{
  "answer": "string",
  "session_id": "string",
  "sources": [
    {
      "content": "string",
      "metadata": {},
      "score": 0.95
    }
  ],
  "rag_used": true,
  "graphrag_used": false,
  "confidence": 0.85
}
```

### 文档管理接口

#### 上传文档
```http
POST /api/v1/documents/upload
Authorization: Bearer {token}
Content-Type: multipart/form-data

file: <binary>

Response:
{
  "status": "success",
  "filename": "document.pdf",
  "message": "文档上传并索引成功"
}
```

### 知识图谱接口

#### 构建图谱
```http
POST /api/v1/graph/build
Authorization: Bearer {token}
Content-Type: application/json

{
  "text": "string",
  "auto_build": true
}

Response:
{
  "status": "success",
  "entities_created": 15,
  "message": "知识图谱构建成功"
}
```

## 📝 开发规范

### 代码风格

#### Python (Backend)
- 遵循PEP 8规范
- 使用类型注解
- 函数和类添加docstring
- 变量命名使用snake_case
- 类名使用PascalCase

```python
from typing import List, Optional
from pydantic import BaseModel

class ChatRequest(BaseModel):
    """聊天请求模型"""
    message: str
    session_id: Optional[str] = None
    use_rag: bool = True

def generate_answer(question: str) -> dict:
    """生成答案
    
    Args:
        question: 用户问题
        
    Returns:
        包含答案和元数据的字典
    """
    pass
```

#### TypeScript (Frontend)
- 使用ESLint和Prettier
- 组件使用函数式组件
- 使用Hooks管理状态
- 接口定义使用interface
- 类型定义使用type

```typescript
interface ChatMessage {
  id: string;
  content: string;
  role: 'user' | 'assistant';
  timestamp: Date;
}

const ChatPage: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  
  useEffect(() => {
    // 初始化逻辑
  }, []);
  
  return <div>...</div>;
};
```

### Git提交规范

使用约定式提交（Conventional Commits）：

```
<type>(<scope>): <subject>

<body>

<footer>
```

类型：
- `feat`: 新功能
- `fix`: 修复bug
- `docs`: 文档更新
- `style`: 代码格式调整
- `refactor`: 重构代码
- `test`: 测试相关
- `chore`: 构建/工具相关

示例：
```bash
git commit -m "feat(chat): 添加多轮对话支持"
git commit -m "fix(auth): 修复JWT过期处理问题"
git commit -m "docs(readme): 更新安装说明"
```

## 🧪 测试指南

### 后端测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_api.py

# 生成覆盖率报告
pytest --cov=app --cov-report=html

# 查看详细输出
pytest -v -s
```

### 前端测试

```bash
# 运行单元测试
npm test

# 运行E2E测试
npm run test:e2e

# 生成覆盖率报告
npm run test:coverage
```

### 集成测试

```bash
# 启动测试环境
docker-compose -f docker-compose.test.yml up -d

# 运行集成测试
pytest tests/integration/

# 清理环境
docker-compose -f docker-compose.test.yml down -v
```

## 🚀 部署指南

### Docker部署

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 生产环境配置

1. **环境变量配置**
   - 修改`.env`文件中的敏感配置
   - 使用强密码和密钥
   - 配置HTTPS证书

2. **性能优化**
   - 启用Redis缓存
   - 配置负载均衡
   - 启用CDN加速

3. **监控配置**
   - 配置日志收集
   - 设置告警规则
   - 监控系统性能

## 📚 参考资料

- [FastAPI官方文档](https://fastapi.tiangolo.com/)
- [React官方文档](https://react.dev/)
- [LangChain文档](https://python.langchain.com/)
- [Neo4j文档](https://neo4j.com/docs/)
- [ChromaDB文档](https://docs.trychroma.com/)

## 🆘 常见问题

### Q: 如何调试RAG检索结果？
A: 可以通过`/api/v1/chat/search`接口直接查看检索到的文档块和相关性分数。

### Q: 如何添加新的文档类型支持？
A: 在`backend/app/services/rag/rag_service.py`的`load_documents`方法中添加对应的loader。

### Q: 如何优化图谱查询性能？
A: 可以通过调整Neo4j的索引配置、使用缓存、优化Cypher查询语句等方式。

## 📞 技术支持

如有问题，请提交Issue或联系开发团队。

---

**Happy Coding! 🎉**

