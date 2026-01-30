# 智能客服系统开发计划

## 项目概述

**项目名称**: 智能客服系统 (Intelligent Customer Service System)  
**项目类型**: 全栈Web应用  
**核心技术**: RAG + GraphRAG  
**部署方式**: Docker容器化  
**开发状态**: 已完成 ✅  

## 技术架构

### 前端技术栈
- **框架**: React (通过CDN引入)
- **UI框架**: Bootstrap 5.3.0
- **HTTP客户端**: Axios
- **样式**: 自定义CSS + 渐变设计

### 后端技术栈
- **框架**: FastAPI 0.104+
- **Python版本**: 3.12
- **向量数据库**: ChromaDB
- **知识图谱**: NetworkX
- **框架**: LangChain

### 部署技术栈
- **容器化**: Docker + Docker Compose
- **Web服务器**: Nginx
- **反向代理**: Nginx

## 核心功能模块

### 1. RAG检索引擎
**文件**: `backend/core/rag_engine.py`

**功能**:
- 文档向量化存储
- 语义相似度检索
- 上下文增强生成
- 支持批量添加文档

**技术要点**:
- 使用ChromaDB作为向量数据库
- 使用LangChain进行文档处理
- 支持持久化存储

### 2. GraphRAG图增强引擎
**文件**: `backend/core/graph_rag_engine.py`

**功能**:
- 知识图谱构建
- 实体关系提取
- 图遍历检索
- 混合检索策略

**技术要点**:
- 使用NetworkX构建图谱
- 实体节点和文档节点分离
- 支持多跳推理

### 3. 智能问答API
**文件**: `backend/main.py`

**端点**:
- `POST /api/v1/chat` - 智能问答
- `GET /api/v1/stats` - 获取统计信息
- `POST /api/v1/knowledge/add` - 添加知识
- `POST /api/v1/knowledge/batch` - 批量添加
- `POST /api/v1/documents/upload` - 文档上传
- `DELETE /api/v1/knowledge/clear` - 清空知识库
- `GET /health` - 健康检查

### 4. 前端界面

#### 聊天界面
**文件**: `frontend/index.html`

**功能**:
- 实时聊天对话
- 消息展示和动画
- 系统统计面板
- 响应式设计

#### 知识库管理
**文件**: `frontend/knowledge.html`

**功能**:
- 添加知识
- 上传文档
- 批量导入
- 知识库统计
- 操作日志

### 5. 数据管理

#### 示例知识库
**文件**: `knowledge_base/sample_data.py`

**包含**:
- 6个示例文档
- 涵盖技术介绍、产品说明、FAQ等
- 包含实体和关系定义

#### 数据初始化
**文件**: `backend/init_data.py`

**功能**:
- 加载示例数据
- 构建向量索引
- 构建知识图谱
- 显示统计信息

### 6. 测试套件

#### 后端测试
**文件**: `tests/test_backend.py`

**测试覆盖**:
- 健康检查测试
- 知识库操作测试
- 聊天API测试
- 统计信息测试
- 文档上传测试

### 7. Docker部署

#### 配置文件
- `docker-compose.yml` - 服务编排
- `backend/Dockerfile` - 后端容器
- `docker/nginx.conf` - Nginx配置

#### 启动脚本
- `start.sh` - Linux/Mac启动脚本
- `start.bat` - Windows启动脚本

## 项目结构

```
intelligent-customer-service/
├── backend/                      # 后端服务
│   ├── core/                    # 核心引擎
│   │   ├── __init__.py
│   │   ├── rag_engine.py       # RAG检索引擎
│   │   └── graph_rag_engine.py # GraphRAG引擎
│   ├── main.py                 # FastAPI主应用
│   ├── config.py               # 配置管理
│   ├── models.py               # 数据模型
│   ├── init_data.py            # 数据初始化
│   ├── requirements.txt        # Python依赖
│   ├── Dockerfile             # Docker配置
│   └── .env.example           # 环境变量示例
├── frontend/                   # 前端应用
│   ├── index.html             # 聊天界面
│   └── knowledge.html         # 知识库管理
├── knowledge_base/            # 知识库数据
│   └── sample_data.py        # 示例数据
├── tests/                    # 测试文件
│   └── test_backend.py      # 后端测试
├── docker/                   # Docker配置
│   └── nginx.conf           # Nginx配置
├── data/                    # 数据目录（运行时生成）
│   ├── chroma/             # 向量数据库
│   └── graph/              # 知识图谱
├── docker-compose.yml      # Docker编排
├── start.sh               # Linux启动脚本
├── start.bat             # Windows启动脚本
├── requirements.txt      # Python依赖
├── README.md            # 项目文档
├── plan.md             # 开发计划（本文件）
└── .env                # 环境变量
```

## 部署指南

### 方式1: Docker部署（推荐）

```bash
# 1. 克隆项目
git clone <repository>
cd intelligent-customer-service

# 2. 配置环境变量
cp backend/.env.example backend/.env

# 3. 启动服务
chmod +x start.sh
./start.sh

# Windows用户
start.bat

# 4. 访问应用
# 前端: http://localhost
# 后端API: http://localhost:8000
# API文档: http://localhost:8000/docs
```

### 方式2: 本地开发

#### 后端
```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 初始化数据
python init_data.py

# 启动服务
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端
```bash
cd frontend

# 启动HTTP服务器
python -m http.server 3000
```

## 测试指南

### 运行测试

```bash
# 后端测试
cd tests
pytest test_backend.py -v

# 使用pytest运行所有测试
pytest -v

# 运行特定测试
pytest test_backend.py::TestChatAPI -v
```

### 测试覆盖

- ✅ API端点测试
- ✅ RAG检索测试
- ✅ GraphRAG检索测试
- ✅ 知识库操作测试
- ✅ 文档上传测试

## 使用指南

### 1. 添加知识

**方式1: 界面添加**
1. 访问知识库管理页面
2. 点击"添加知识"标签
3. 输入知识内容和元数据
4. 点击"添加到知识库"

**方式2: API调用**
```bash
curl -X POST "http://localhost:8000/api/v1/knowledge/add" \
  -H "Content-Type: application/json" \
  -d '{"text": "知识内容", "metadata": {"category": "技术介绍"}}'
```

### 2. 智能问答

**方式1: 界面对话**
1. 访问聊天界面
2. 在输入框输入问题
3. 点击发送按钮

**方式2: API调用**
```bash
curl -X POST "http://localhost:8000/api/v1/chat" \
  -H "Content-Type: application/json" \
  -d '{"query": "什么是RAG技术？", "use_graph": true}'
```

### 3. 上传文档

支持格式: TXT, MD, PDF, DOCX  
最大文件: 10MB

## 性能优化

### 已实现的优化
1. **向量检索优化**: 使用ChromaDB的高效索引
2. **图谱检索优化**: 使用NetworkX的快速图算法
3. **批量操作**: 支持批量添加文档
4. **缓存机制**: 统计信息缓存30秒

### 未来优化方向
1. 引入LLM进行更智能的回答生成
2. 添加Redis缓存层
3. 实现更复杂的实体识别
4. 支持更多文档格式

## 安全考虑

1. **CORS配置**: 支持跨域访问
2. **文件上传限制**: 大小和类型限制
3. **输入验证**: 使用Pydantic进行数据验证
4. **错误处理**: 完善的异常处理机制

## 监控和日志

- **日志级别**: INFO
- **日志格式**: 标准格式
- **统计信息**: 实时显示在界面

## 扩展性

### 支持的扩展
1. **多语言**: 可扩展到多语言支持
2. **多模型**: 可替换不同的嵌入模型
3. **多存储**: 可切换不同的向量数据库
4. **多部署**: 支持Kubernetes等编排工具

## 维护指南

### 常见问题

**Q: Docker启动失败？**  
A: 检查端口是否被占用，确保Docker服务运行正常

**Q: 知识库为空？**  
A: 运行初始化脚本: `docker-compose exec backend python init_data.py`

**Q: API无法访问？**  
A: 检查后端服务是否启动: `docker-compose ps`

## 更新日志

### v1.0.0 (2025-01-26)
- ✅ 完成RAG检索引擎
- ✅ 完成GraphRAG图增强引擎
- ✅ 完成前端聊天界面
- ✅ 完成知识库管理界面
- ✅ 完成Docker部署配置
- ✅ 完成测试套件
- ✅ 完成示例知识库数据
- ✅ 完成项目文档

## 贡献者

- AI Developer (Manager Agent)

## 许可证

MIT License

## 联系方式

- 项目主页: [GitHub]
- 问题反馈: [Issues]

---

**项目状态**: ✅ 已完成  
**最后更新**: 2025-01-26  
**版本**: v1.0.0

