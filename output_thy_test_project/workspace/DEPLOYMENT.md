# 智能客服系统 - 详细部署文档

## 目录
1. [系统要求](#系统要求)
2. [快速部署](#快速部署)
3. [详细配置](#详细配置)
4. [服务说明](#服务说明)
5. [监控与维护](#监控与维护)
6. [故障排查](#故障排查)
7. [性能优化](#性能优化)

## 系统要求

### 硬件要求
- CPU: 4核以上推荐
- 内存: 8GB以上推荐（16GB更佳）
- 磁盘: 50GB以上可用空间
- 网络: 稳定的互联网连接

### 软件要求
- 操作系统: Linux/Mac/Windows
- Docker: 20.10+
- Docker Compose: 2.0+
- Git: 2.0+

## 快速部署

### 方式一：一键启动（推荐）

```bash
# 1. 克隆项目
git clone <repository-url>
cd intelligent-cs-system

# 2. 配置环境变量
cp .env.example .env
nano .env  # 编辑配置，填入API密钥

# 3. 启动服务
chmod +x start.sh
./start.sh
```

### 方式二：手动启动

```bash
# 1. 创建环境配置
cp .env.example .env

# 2. 编辑.env文件，必须配置：
# - OPENAI_API_KEY=your-key-here
# - OPENAI_API_BASE=https://api.openai.com/v1

# 3. 创建数据目录
mkdir -p data/{postgres,redis,chroma,neo4j}
mkdir -p backend/{uploads,logs}

# 4. 启动所有服务
docker-compose up -d --build

# 5. 查看启动日志
docker-compose logs -f
```

## 详细配置

### 环境变量说明

#### 必须配置
```bash
# OpenAI配置（必须）
OPENAI_API_KEY=sk-your-openai-api-key
OPENAI_API_BASE=https://api.openai.com/v1
OPENAI_MODEL=gpt-4
```

#### 可选配置
```bash
# 应用配置
DEBUG=True
APP_NAME=智能客服系统
APP_VERSION=1.0.0

# 数据库配置
DATABASE_URL=postgresql://postgres:postgres@db:5432/intelligent_cs
REDIS_URL=redis://redis:6379/0

# 向量数据库
CHROMA_HOST=chroma
CHROMA_PORT=8000

# 图数据库
NEO4J_URI=bolt://neo4j:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=neo4j123

# RAG配置
CHUNK_SIZE=512
CHUNK_OVERLAP=50
TOP_K_RETRIEVAL=5

# JWT配置
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080
```

### 使用本地LLM

```bash
# 修改.env文件
OPENAI_API_BASE=http://localhost:11434/v1  # Ollama
OPENAI_MODEL=llama2

# 或使用其他兼容OpenAI API的服务
OPENAI_API_BASE=http://your-local-llm-api/v1
```

### 使用其他向量数据库

系统默认使用ChromaDB，可以替换为：
- Weaviate
- Pinecone
- Qdrant
- Milvus

修改`backend/app/services/rag/vector_store.py`中的实现。

## 服务说明

### 服务架构图

```
                    ┌─────────────┐
                    │   Nginx     │
                    │   :80       │
                    └──────┬──────┘
                           │
                ┌──────────┼──────────┐
                │                     │
         ┌──────▼──────┐      ┌──────▼──────┐
         │   Frontend  │      │   Backend   │
         │   React     │      │   FastAPI   │
         │   :80       │      │   :8000     │
         └─────────────┘      └──────┬──────┘
                                     │
                ┌────────────────────┼────────────────────┐
                │                    │                    │
         ┌──────▼──────┐     ┌──────▼──────┐     ┌──────▼──────┐
         │ PostgreSQL  │     │  ChromaDB   │     │   Neo4j     │
         │   :5432     │     │   :8001     │     │   :7687     │
         └─────────────┘     └─────────────┘     └─────────────┘
                                     │
                              ┌──────▼──────┐
                              │   Redis     │
                              │   :6379     │
                              └─────────────┘
```

### 核心服务

#### 1. Backend API (端口8000)
- **功能**: 处理所有业务逻辑
- **健康检查**: http://localhost:8000/health
- **API文档**: http://localhost:8000/docs
- **日志**: docker-compose logs -f backend

#### 2. Frontend Web (端口80)
- **功能**: 用户界面
- **访问**: http://localhost
- **技术**: React + Ant Design

#### 3. PostgreSQL (端口5432)
- **功能**: 存储用户数据、对话历史
- **数据卷**: postgres_data
- **备份**: docker exec postgres pg_dump

#### 4. ChromaDB (端口8001)
- **功能**: 向量存储和检索
- **数据卷**: chroma_data
- **管理**: http://localhost:8001

#### 5. Neo4j (端口7474/7687)
- **功能**: 知识图谱存储
- **浏览器**: http://localhost:7474
- **数据卷**: neo4j_data
- **认证**: neo4j/neo4j123

#### 6. Redis (端口6379)
- **功能**: 缓存和会话管理
- **数据卷**: redis_data

### 端口映射

| 服务 | 内部端口 | 外部端口 | 说明 |
|------|---------|---------|------|
| Frontend | 80 | 80 | Web界面 |
| Backend | 8000 | 8000 | API服务 |
| PostgreSQL | 5432 | 5432 | 数据库 |
| Redis | 6379 | 6379 | 缓存 |
| ChromaDB | 8000 | 8001 | 向量库 |
| Neo4j HTTP | 7474 | 7474 | 图库Web |
| Neo4j Bolt | 7687 | 7687 | 图库协议 |

## 监控与维护

### 查看服务状态
```bash
docker-compose ps
```

### 查看日志
```bash
# 所有服务
docker-compose logs -f

# 特定服务
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f neo4j
```

### 重启服务
```bash
# 重启所有
docker-compose restart

# 重启特定服务
docker-compose restart backend
```

### 停止服务
```bash
# 停止所有
docker-compose down

# 停止并删除数据
docker-compose down -v
```

### 数据备份
```bash
# PostgreSQL备份
docker exec intelligent_cs_db pg_dump -U postgres intelligent_cs > backup.sql

# 恢复
docker exec -i intelligent_cs_db psql -U postgres intelligent_cs < backup.sql

# 备份整个数据卷
docker run --rm -v intelligent_cs_network_postgres_data:/data -v $(pwd):/backup \
  ubuntu tar czf /backup/postgres_backup.tar.gz /data
```

### 数据清理
```bash
# 清理未使用的镜像
docker image prune -a

# 清理未使用的数据卷
docker volume prune

# 清理构建缓存
docker builder prune
```

## 故障排查

### 问题1: 服务无法启动

**症状**: docker-compose up失败

**解决**:
```bash
# 查看详细错误
docker-compose up --no-deps --build

# 检查端口占用
lsof -i :8000
lsof -i :80

# 清理并重启
docker-compose down -v
docker-compose up -d --build
```

### 问题2: API请求失败

**症状**: 502 Bad Gateway

**解决**:
```bash
# 检查后端服务
docker-compose logs backend

# 进入后端容器调试
docker-compose exec backend bash

# 检查环境变量
docker-compose exec backend env | grep OPENAI
```

### 问题3: 文档处理失败

**症状**: 上传文档后处理卡住

**解决**:
```bash
# 检查ChromaDB
docker-compose logs chroma

# 检查Neo4j
docker-compose logs neo4j

# 重启相关服务
docker-compose restart chroma neo4j
```

### 问题4: 内存不足

**症状**: 容器被OOM Killer终止

**解决**:
```bash
# 增加Docker内存限制
# 编辑docker-compose.yml添加：
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 4G
```

### 问题5: OpenAI API错误

**症状**: 401 Unauthorized

**解决**:
```bash
# 检查API密钥
cat .env | grep OPENAI_API_KEY

# 测试API连接
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer YOUR_API_KEY"

# 如果使用代理，检查网络
docker-compose exec backend ping api.openai.com
```

## 性能优化

### 1. 数据库优化

```sql
-- PostgreSQL优化
ALTER DATABASE intelligent_cs SET shared_buffers = '256MB';
ALTER DATABASE intelligent_cs SET effective_cache_size = '1GB';
ALTER DATABASE intelligent_cs SET maintenance_work_mem = '64MB';

-- 创建索引
CREATE INDEX idx_messages_conversation ON messages(conversation_id);
CREATE INDEX idx_documents_status ON documents(status);
```

### 2. 向量检索优化

```python
# 修改backend/app/services/rag/vector_store.py
# 增加检索结果数量
TOP_K_RETRIEVAL = 10

# 使用更高效的嵌入模型
# 改用text-embedding-3-large
```

### 3. 缓存策略

```python
# Redis缓存常用查询
# 对话历史缓存30分钟
# 文档列表缓存10分钟
```

### 4. 资源限制

```yaml
# docker-compose.yml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 4G
        reservations:
          cpus: '1.0'
          memory: 2G
```

### 5. 负载均衡

```bash
# 启动多个后端实例
docker-compose up -d --scale backend=3

# 使用Nginx负载均衡
# 修改nginx.conf配置upstream
```

## 安全建议

### 1. 修改默认密码
```bash
# PostgreSQL
POSTGRES_PASSWORD=your-strong-password

# Neo4j
NEO4J_PASSWORD=your-strong-password

# JWT
SECRET_KEY=your-random-secret-key
```

### 2. 启用HTTPS
```nginx
# nginx.conf添加SSL配置
ssl_certificate /path/to/cert.pem;
ssl_certificate_key /path/to/key.pem;
```

### 3. 网络隔离
```yaml
# docker-compose.yml
networks:
  default:
    driver: bridge
    internal: false  # 设为true隔离外网
```

### 4. 定期更新
```bash
# 更新基础镜像
docker-compose pull
docker-compose up -d --build
```

## 生产环境部署

### 使用真实域名
```nginx
server {
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl;
    server_name yourdomain.com;
    # SSL配置
}
```

### 使用云数据库
```env
# 替换本地数据库为云服务
DATABASE_URL=postgresql://user:pass@cloud-db.com:5432/db
REDIS_URL=redis://cloud-redis.com:6379/0
```

### 监控和告警
```bash
# 安装监控工具
docker run -d -p 9090:9090 prom/prometheus
docker run -d -p 3000:3000 grafana/grafana
```

---

## 获取帮助

- 文档: [README.md](README.md)
- 问题反馈: [GitHub Issues]
- 技术支持: support@example.com

