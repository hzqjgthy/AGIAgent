# 🚀 智能客服系统 - 部署指南

本文档提供详细的部署说明，包括开发环境、生产环境和Docker环境的部署步骤。

---

## 📋 目录

- [环境要求](#环境要求)
- [快速部署（推荐）](#快速部署推荐)
- [手动部署](#手动部署)
- [生产环境配置](#生产环境配置)
- [故障排查](#故障排查)
- [性能优化](#性能优化)

---

## 🔧 环境要求

### 最低配置

- **CPU**: 4核心
- **内存**: 8GB RAM
- **磁盘**: 20GB 可用空间
- **操作系统**: Linux/macOS/Windows with WSL2

### 软件要求

- **Docker**: 20.10+
- **Docker Compose**: 2.0+
- **Git**: 2.0+
- **OpenAI API Key**: [获取地址](https://platform.openai.com/api-keys)

---

## ⚡ 快速部署（推荐）

### 步骤1: 获取代码

```bash
# 克隆项目
git clone <repository-url>
cd customer-service-system
```

### 步骤2: 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件，必须配置以下关键参数：
# - OPENAI_API_KEY: 你的OpenAI API密钥（必需）
# - SECRET_KEY: JWT密钥（生产环境必须修改）

# 使用你喜欢的编辑器打开
vim .env
# 或
nano .env
```

**重要配置项说明：**

```bash
# 必需配置
OPENAI_API_KEY=sk-xxx  # 替换为你的真实API Key

# 生产环境建议修改
SECRET_KEY=your-random-secret-key-here  # 使用强随机字符串

# 可选配置
CHUNK_SIZE=512           # 文档分块大小
TOP_K_RESULTS=5          # 检索返回数量
```

### 步骤3: 一键启动

```bash
# 赋予执行权限
chmod +x start.sh

# 启动所有服务
./start.sh
```

启动脚本会自动：
1. 检查Docker环境
2. 创建必要的目录
3. 构建Docker镜像
4. 启动所有服务（PostgreSQL、Redis、Neo4j、Backend、Frontend、Nginx）
5. 等待服务就绪
6. 显示访问地址

### 步骤4: 验证部署

```bash
# 运行状态检查
./status.sh
```

或手动验证：

```bash
# 检查后端健康
curl http://localhost:8000/health

# 访问前端
open http://localhost  # macOS
# 或在浏览器打开 http://localhost

# 查看API文档
open http://localhost:8000/docs
```

### 步骤5: 上传测试文档

1. 访问 http://localhost
2. 点击"上传文档"按钮
3. 选择一个测试文档（PDF、DOCX、TXT或MD格式）
4. 系统会自动处理并构建知识库
5. 开始提问测试！

---

## 🛠️ 手动部署

如果你想手动控制部署过程，可以按以下步骤操作：

### 1. 启动数据库服务

```bash
# 只启动数据库层
docker-compose -f docker/docker-compose.yml up -d postgres redis neo4j

# 等待数据库启动（约30秒）
sleep 30
```

### 2. 初始化数据库

```bash
# 连接到PostgreSQL
docker-compose -f docker/docker-compose.yml exec postgres psql -U postgres -d customer_service -f /docker-entrypoint-initdb.d/init-db.sql
```

### 3. 启动后端服务

```bash
# 构建并启动后端
docker-compose -f docker/docker-compose.yml up -d --build backend

# 查看后端日志
docker-compose -f docker/docker-compose.yml logs -f backend
```

等待看到类似 `Application startup complete` 的消息。

### 4. 启动前端服务

```bash
# 启动前端和Nginx
docker-compose -f docker/docker-compose.yml up -d frontend nginx
```

### 5. 验证所有服务

```bash
# 查看所有容器状态
docker-compose -f docker/docker-compose.yml ps

# 应该看到所有服务都是 Up 状态
```

---

## 🏭 生产环境配置

### 1. 安全加固

#### 修改默认密码

```bash
# .env 文件中修改
POSTGRES_PASSWORD=your-strong-password
NEO4J_PASSWORD=your-strong-password
```

#### 使用强密钥

```bash
# 生成随机SECRET_KEY
openssl rand -hex 32
```

#### 配置HTTPS

```bash
# 使用 Let's Encrypt 获取免费SSL证书
certbot certonly --standalone -d your-domain.com

# 修改 nginx.conf，添加SSL配置
```

### 2. 性能优化

#### 数据库优化

```yaml
# docker-compose.yml 中添加
postgres:
  command:

    - "postgres"
    - "-c"
    - "shared_buffers=2GB"
    - "-c"
    - "max_connections=200"
```

#### Neo4j优化

```yaml
neo4j:
  environment:
    NEO4J_dbms_memory_heap_initial__size: 2G
    NEO4J_dbms_memory_heap_max__size: 2G
```

#### 后端扩展

```bash
# 启动多个后端实例
docker-compose -f docker/docker-compose.yml up -d --scale backend=3
```

### 3. 监控配置

#### 日志管理

```bash
# 配置日志轮转
# docker-compose.yml 添加
services:
  backend:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

#### 健康检查

```bash
# 添加到 crontab
*/5 * * * * /path/to/status.sh >> /var/log/cs-health.log 2>&1
```

### 4. 备份策略

#### 数据库备份

```bash
# 创建备份脚本
cat > backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/backup/cs-$(date +%Y%m%d)"
mkdir -p $BACKUP_DIR

# PostgreSQL备份
docker-compose exec postgres pg_dump -U postgres customer_service > $BACKUP_DIR/postgres.sql

# Neo4j备份
docker-compose exec neo4j neo4j-admin backup --backup-dir=/backup --name=neo4j-backup

# 向量数据库备份
docker cp cs_backend:/app/chroma_db $BACKUP_DIR/

# 压缩
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
rm -rf $BACKUP_DIR

echo "Backup completed: $BACKUP_DIR.tar.gz"
EOF

chmod +x backup.sh
```

---

## 🔍 故障排查

### 问题1: 容器无法启动

**症状**: `docker-compose up` 失败

**解决方案**:
```bash
# 查看详细日志
docker-compose -f docker/docker-compose.yml logs

# 检查端口占用
lsof -i :8000
lsof -i :5432

# 清理并重启
docker-compose -f docker/docker-compose.yml down -v
docker-compose -f docker/docker-compose.yml up -d
```

### 问题2: OpenAI API错误

**症状**: 返回401或403错误

**解决方案**:
```bash
# 检查API Key
cat .env | grep OPENAI_API_KEY

# 测试API Key
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer YOUR_API_KEY"

# 确认账户有余额
# 登录 https://platform.openai.com/account/billing
```

### 问题3: 数据库连接失败

**症状**: `connection refused` 错误

**解决方案**:
```bash
# 检查数据库状态
docker-compose ps postgres

# 测试连接
docker-compose exec postgres pg_isready

# 查看数据库日志
docker-compose logs postgres
```

### 问题4: 前端无法访问后端

**症状**: API请求失败

**解决方案**:
```bash
# 检查Nginx配置
docker-compose exec nginx nginx -t

# 查看Nginx日志
docker-compose logs nginx

# 确认后端可访问
curl http://localhost:8000/health
```

### 问题5: 内存不足

**症状**: 容器被OOM Killer杀死

**解决方案**:
```bash
# 增加Docker内存限制
# 或在 docker-compose.yml 中限制服务内存
services:
  backend:
    deploy:
      resources:
        limits:
          memory: 2G
```

---

## 📊 性能优化建议

### 1. 向量检索优化

- **调整分块大小**: 根据文档特点调整 `CHUNK_SIZE`
- **使用更好的嵌入模型**: 替换为更大的Sentence Transformer模型
- **增加向量索引**: ChromaDB会自动创建HNSW索引

### 2. 图谱查询优化

- **添加Neo4j索引**: 为常用查询属性创建索引
- **限制查询深度**: 默认深度为2，可根据需要调整
- **使用缓存**: Redis缓存热门查询结果

### 3. 并发处理

- **启用FastAPI异步**: 使用 `async/await` 语法
- **增加Worker数量**: 使用多个Uvicorn worker
- **负载均衡**: 使用Nginx分发请求到多个后端实例

### 4. 缓存策略

```python
# 在代码中添加缓存
from functools import lru_cache

@lru_cache(maxsize=100)
def get_embedding(text: str):
    return embedding_model.encode(text)
```

---

## 🔄 升级和维护

### 升级到新版本

```bash
# 1. 备份数据
./backup.sh

# 2. 拉取最新代码
git pull origin main

# 3. 停止服务
./stop.sh

# 4. 重新构建
docker-compose -f docker/docker-compose.yml build --no-cache

# 5. 启动服务
./start.sh

# 6. 验证
./status.sh
```

### 日常维护

```bash
# 查看日志
docker-compose logs -f --tail=100

# 清理未使用的镜像
docker system prune -a

# 监控资源使用
docker stats

# 数据库VACUUM
docker-compose exec postgres psql -U postgres -d customer_service -c "VACUUM ANALYZE;"
```

---

## 📞 支持和帮助

### 获取帮助

- 查看日志: `./status.sh`
- 运行测试: `./test.sh`
- 查看文档: [README.md](README.md)
- 提交Issue: GitHub Issues

### 有用的命令

```bash
# 快速重启
docker-compose -f docker/docker-compose.yml restart backend

# 进入容器调试
docker-compose -f docker/docker-compose.yml exec backend bash

# 查看资源使用
docker-compose -f docker/docker-compose.yml top

# 完全清理
docker-compose -f docker/docker-compose.yml down -v
```

---

## ✅ 部署检查清单

部署完成后，确认以下项目：

- [ ] 所有容器状态为 `Up`
- [ ] 后端健康检查通过: `curl http://localhost:8000/health`
- [ ] 前端页面可访问: http://localhost
- [ ] API文档可访问: http://localhost:8000/docs
- [ ] Neo4j控制台可访问: http://localhost:7474
- [ ] 可以成功上传文档
- [ ] 可以正常进行对话
- [ ] 日志无严重错误
- [ ] 备份脚本已配置
- [ ] 监控已启用

---

**祝你部署成功！🎉**

如有问题，请参考故障排查部分或联系技术支持。

