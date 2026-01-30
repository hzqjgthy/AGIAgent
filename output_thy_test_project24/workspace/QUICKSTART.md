# ⚡ 智能客服系统 - 快速开始指南

## 30秒快速启动

```bash
# 1. 配置API密钥
cp .env.example .env
# 编辑 .env 文件，填入你的 OPENAI_API_KEY

# 2. 启动系统
./start.sh

# 3. 打开浏览器
open http://localhost
```

就这么简单！🎉

---

## 📋 系统要求

- Docker 20.10+
- Docker Compose 2.0+
- OpenAI API Key（必需）

---

## 🎯 核心功能

### 1. 智能对话
- 基于RAG的语义检索
- 基于GraphRAG的知识图谱推理
- 多轮对话上下文理解

### 2. 知识库管理
- 支持PDF、DOCX、TXT、MD格式
- 自动文档分块和向量化
- 知识图谱自动构建

### 3. 实时检索
- 向量相似度搜索
- 图谱关系推理
- 混合检索策略

---

## 🔗 访问地址

启动成功后，可以访问：

- **前端界面**: http://localhost
- **API文档**: http://localhost:8000/docs
- **Neo4j控制台**: http://localhost:7474 (neo4j/neo4j)
- **健康检查**: http://localhost:8000/health

---

## 🛠️ 常用命令

```bash
# 启动系统
./start.sh

# 检查状态
./status.sh

# 运行测试
./test.sh

# 停止系统
./stop.sh

# 查看日志
docker-compose -f docker/docker-compose.yml logs -f

# 重启后端
docker-compose -f docker/docker-compose.yml restart backend
```

---

## 📚 使用示例

### 示例1：简单对话

1. 访问 http://localhost
2. 在输入框输入：你好
3. 系统会自动检索并回复

### 示例2：上传文档

1. 点击"上传文档"按钮
2. 选择一个PDF或DOCX文件
3. 选择目标知识库
4. 等待处理完成
5. 开始提问文档相关内容

### 示例3：查看知识图谱

1. 点击"知识图谱"按钮
2. 查看实体和关系统计
3. 了解知识库结构

---

## 🔧 配置说明

### 必需配置

```bash
# .env 文件中必须配置
OPENAI_API_KEY=sk-xxx  # 你的OpenAI API密钥
```

### 可选配置

```bash
# 文档分块大小（默认512）
CHUNK_SIZE=512

# 检索返回数量（默认5）
TOP_K_RESULTS=5

# 启用图谱检索（默认true）
GRAPH_ENABLED=true
```

---

## 🐛 故障排查

### 问题：容器无法启动

```bash
# 检查Docker状态
docker ps

# 查看错误日志
docker-compose -f docker/docker-compose.yml logs
```

### 问题：API返回401错误

```bash
# 检查API Key配置
cat .env | grep OPENAI_API_KEY

# 确认API Key有效
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer YOUR_API_KEY"
```

### 问题：前端无法访问

```bash
# 检查Nginx状态
docker-compose ps nginx

# 重启Nginx
docker-compose -f docker/docker-compose.yml restart nginx
```

---

## 📖 详细文档

- **完整文档**: [README.md](README.md)
- **部署指南**: [DEPLOYMENT.md](DEPLOYMENT.md)
- **项目总结**: [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)

---

## 💡 提示

1. **首次使用**：建议先上传几个测试文档，熟悉系统功能
2. **性能优化**：可以调整 `CHUNK_SIZE` 和 `TOP_K_RESULTS` 参数
3. **生产部署**：参考 DEPLOYMENT.md 进行生产环境配置
4. **数据备份**：定期备份 PostgreSQL 和 Neo4j 数据

---

## ✨ 特性亮点

- 🎨 现代化UI设计
- 🤖 双重检索引擎（RAG + GraphRAG）
- 🐳 一键Docker部署
- 📊 实时系统监控
- 🔒 安全的数据存储
- 📈 高性能并发处理

---

## 🎉 开始使用

现在就运行 `./start.sh` 开始体验吧！

如有问题，请参考详细文档或运行 `./status.sh` 检查系统状态。

---

**祝你使用愉快！** 🚀

