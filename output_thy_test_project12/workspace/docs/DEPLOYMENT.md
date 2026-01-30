# 🚀 智能客服系统 - 部署指南

本文档详细介绍了智能客服系统的部署流程，包括开发环境、测试环境和生产环境的部署方案。

---

## 📋 目录

- [环境要求](#环境要求)
- [开发环境部署](#开发环境部署)
- [Docker 部署](#docker-部署)
- [生产环境部署](#生产环境部署)
- [监控与运维](#监控与运维)
- [故障排查](#故障排查)
- [性能优化](#性能优化)

---

## 🔧 环境要求

### 硬件要求

#### 最小配置（开发/测试）
- CPU: 2 核
- 内存: 4GB
- 磁盘: 20GB

#### 推荐配置（生产）
- CPU: 4 核+
- 内存: 8GB+
- 磁盘: 100GB+ SSD

### 软件要求

#### 本地开发
- **操作系统**: Linux/macOS/Windows
- **Python**: 3.12+
- **Node.js**: 18+
- **PostgreSQL**: 15+
- **Neo4j**: 5.15+
- **Redis**: 7.2+

#### Docker 部署
- **Docker**: 20.10+
- **Docker Compose**: 2.0+

---

## 💻 开发环境部署

### 1. 克隆项目

```bash
git clone https://github.com/yourusername/intelligent-customer-service.git
cd intelligent-customer-service
```

### 2. 后端设置

#### 2.1 创建虚拟环境

```bash
cd backend
python -m venv venv

# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

#### 2.2 安装依赖

```bash
pip install -r requirements.txt
```

#### 2.3 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，设置必要的环境变量：

```env
# 必须配置
OPENAI_API_KEY=your-actual-openai-api-key

# 数据库配置
DATABASE_URL=postgresql://admin:admin123@localhost:5432/intelligent_cs
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password123

# Redis配置
REDIS_URL=redis://localhost:6379/0
```

#### 2.4 启动数据库服务

```bash
# 使用 Docker 启动数据库
cd ../docker
docker-compose up -d postgres neo4j redis

# 或使用本地安装的服务
```

#### 2.5 初始化数据库

```bash
cd ../backend
# 创建数据库表
python -c "from app.core.database import engine, Base; Base.metadata.create_all(bind=engine)"
```

#### 2.6 启动后端服务

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问 API 文档: http://localhost:8000/api/docs

### 3. 前端设置

#### 3.1 安装依赖

```bash
cd frontend
npm install
```

#### 3.2 配置环境变量

创建 `.env` 文件：

```env
REACT_APP_API_URL=http://localhost:8000
REACT_APP_WS_URL=ws://localhost:8000
```

#### 3.3 启动开发服务器

```bash
npm start
```

访问应用: http://localhost:3000

---

## 🐳 Docker 部署

### 快速启动

#### 1. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env` 文件，设置 `OPENAI_API_KEY`。

#### 2. 启动服务

```bash
cd docker
chmod +x start.sh
./start.sh start
```

启动脚本会自动：
- ✅ 检查系统依赖
- ✅ 验证环境变量
- ✅ 创建必要目录
- ✅ 构建 Docker 镜像
- ✅ 启动所有服务
- ✅ 等待服务就绪

#### 3. 访问服务

- **前端**: http://localhost
- **API**: http://localhost:8000/api/docs
- **Neo4j**: http://localhost:7474
- **Adminer**: http://localhost:5050

### Docker Compose 服务说明

```yaml
services:
  postgres:     # PostgreSQL 数据库
  neo4j:        # Neo4j 图数据库
  redis:        # Redis 缓存
  backend:      # FastAPI 后端服务
  celery:       # 异步任务队列（可选）
  frontend:     # React 前端应用
  nginx:        # Nginx 反向代理
```

### 常用命令

```bash
# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f [service_name]

# 重启服务
docker-compose restart [service_name]

# 停止所有服务
docker-compose down

# 停止并删除数据
docker-compose down -v

# 进入容器
docker-compose exec backend bash
docker-compose exec postgres psql -U admin -d intelligent_cs
```

---

## 🌐 生产环境部署

### 1. 服务器准备

#### 1.1 系统更新

```bash
# Ubuntu/Debian
sudo apt update && sudo apt upgrade -y

# CentOS/RHEL
sudo yum update -y
```

#### 1.2 安装 Docker

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 安装 Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 2. 配置域名和 SSL

#### 2.1 获取 SSL 证书

使用 Let's Encrypt 免费证书：

```bash
# 安装 Certbot
sudo apt install certbot python3-certbot-nginx -y

# 获取证书
sudo certbot --nginx -d your-domain.com -d www.your-domain.com
```

#### 2.2 配置 Nginx

编辑 `docker/nginx/nginx.prod.conf`：

```nginx
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/nginx/ssl/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location / {
        proxy_pass http://frontend:80;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /api/ {
        proxy_pass http://backend:8000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /ws/ {
        proxy_pass http://backend:8000/ws/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

### 3. 创建生产配置

创建 `docker/docker-compose.prod.yml`：

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15-alpine
    restart: always
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    volumes:

      - postgres_data:/var/lib/postgresql/data
    networks:

      - app_network

  neo4j:
    image: neo4j:5.15-community
    restart: always
    environment:
      NEO4J_AUTH: ${NEO4J_AUTH}
      NEO4J_dbms_memory_heap_max__size: 2G
    volumes:

      - neo4j_data:/data
    networks:

      - app_network

  backend:
    build:
      context: ../backend
      dockerfile: Dockerfile.prod
    restart: always
    environment:

      - DATABASE_URL=${DATABASE_URL}
      - NEO4J_URI=${NEO4J_URI}
      - OPENAI_API_KEY=${OPENAI_API_KEY}
    depends_on:

      - postgres
      - neo4j
    networks:

      - app_network

  frontend:
    build:
      context: ../frontend
      dockerfile: Dockerfile.prod
    restart: always
    networks:

      - app_network

  nginx:
    image: nginx:alpine
    restart: always
    ports:

      - "80:80"
      - "443:443"
    volumes:

      - ./nginx.prod.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:

      - frontend
      - backend
    networks:

      - app_network

volumes:
  postgres_data:
  neo4j_data:

networks:
  app_network:
    driver: bridge
```

### 4. 启动生产服务

```bash
cd docker
docker-compose -f docker-compose.prod.yml up -d
```

### 5. 设置防火墙

```bash
# Ubuntu/Debian
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# CentOS/RHEL
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

### 6. 配置自动重启

创建 systemd 服务：

```bash
sudo nano /etc/systemd/system/intelligent-cs.service
```

内容：

```ini
[Unit]
Description=Intelligent Customer Service
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/path/to/docker
ExecStart=/usr/local/bin/docker-compose -f docker-compose.prod.yml up -d
ExecStop=/usr/local/bin/docker-compose -f docker-compose.prod.yml down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
```

启用服务：

```bash
sudo systemctl enable intelligent-cs.service
sudo systemctl start intelligent-cs.service
```

---

## 📊 监控与运维

### 1. 日志管理

#### 查看日志

```bash
# 查看所有服务日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend
docker-compose logs -f frontend

# 查看最近 100 行日志
docker-compose logs --tail=100 backend
```

#### 日志轮转

配置 `/etc/logrotate.d/docker-compose`：

```
/path/to/docker/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 0644 www-data www-data
    sharedscripts
    postrotate
        docker-compose exec backend pkill -SIGUSR1 -f "python"
    endscript
}
```

### 2. 性能监控

#### 2.1 容器监控

```bash
# 查看容器资源使用
docker stats

# 查看特定容器
docker stats backend frontend
```

#### 2.2 数据库监控

**PostgreSQL**:
```bash
# 连接数据库
docker-compose exec postgres psql -U admin -d intelligent_cs

# 查看连接数
SELECT count(*) FROM pg_stat_activity;

# 查看慢查询
SELECT query, mean_exec_time FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;
```

**Neo4j**:
```bash
# 访问 Neo4j 浏览器
http://your-domain:7474

# 查看数据库状态
CALL dbms.components() YIELD name, versions, edition
```

### 3. 健康检查

#### 创建健康检查脚本

```bash
#!/bin/bash
# health_check.sh

services=(
    "http://localhost/api/health"
    "http://localhost/"
    "http://localhost:7474"
)

for url in "${services[@]}"; do
    if curl -f -s "$url" > /dev/null; then
        echo "✓ $url is healthy"
    else
        echo "✗ $url is down"
        # 发送告警
        # curl -X POST "https://api.notify.com/alert" -d "Service down: $url"
    fi
done
```

设置定时任务：

```bash
# 添加到 crontab
crontab -e

# 每 5 分钟检查一次
*/5 * * * * /path/to/health_check.sh >> /var/log/health_check.log 2>&1
```

### 4. 备份策略

#### 4.1 数据库备份

```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backup/$(date +%Y%m%d)"
mkdir -p "$BACKUP_DIR"

# 备份 PostgreSQL
docker-compose exec -T postgres pg_dump -U admin intelligent_cs > "$BACKUP_DIR/postgres_backup.sql"

# 备份 Neo4j
docker-compose exec neo4j neo4j-admin database dump neo4j --to-path=/backups
docker cp neo4j:/backups/neo4j-backup.dump "$BACKUP_DIR/"

# 备份上传文件
docker cp backend:/app/uploads "$BACKUP_DIR/"

# 压缩备份
tar -czf "$BACKUP_DIR.tar.gz" "$BACKUP_DIR"
rm -rf "$BACKUP_DIR"

# 删除 30 天前的备份
find /backup -name "*.tar.gz" -mtime +30 -delete
```

#### 4.2 自动备份

```bash
# 添加到 crontab
crontab -e

# 每天凌晨 2 点备份
0 2 * * * /path/to/backup.sh
```

---

## 🔍 故障排查

### 常见问题

#### 1. 服务无法启动

**问题**: Docker 容器启动失败

**解决方案**:
```bash
# 查看容器日志
docker-compose logs [service_name]

# 检查端口占用
sudo netstat -tulpn | grep :8000

# 重新构建镜像
docker-compose build --no-cache [service_name]
```

#### 2. 数据库连接失败

**问题**: 无法连接到 PostgreSQL

**解决方案**:
```bash
# 检查数据库状态
docker-compose ps postgres

# 检查数据库日志
docker-compose logs postgres

# 测试连接
docker-compose exec postgres pg_isready -U admin
```

#### 3. API 返回 500 错误

**问题**: 后端 API 内部错误

**解决方案**:
```bash
# 查看后端日志
docker-compose logs -f backend

# 检查环境变量
docker-compose exec backend env | grep OPENAI

# 进入容器调试
docker-compose exec backend bash
```

#### 4. 前端页面无法访问

**问题**: 前端页面加载失败

**解决方案**:
```bash
# 检查 Nginx 配置
docker-compose logs nginx

# 检查前端构建
docker-compose exec frontend ls -la /usr/share/nginx/html

# 重启 Nginx
docker-compose restart nginx
```

#### 5. Neo4j 内存不足

**问题**: Neo4j 启动失败，内存溢出

**解决方案**:
```yaml
# 调整 docker-compose.yml 中的 Neo4j 内存配置
neo4j:
  environment:
    NEO4J_dbms_memory_heap_initial__size: 512m
    NEO4J_dbms_memory_heap_max__size: 2G
    NEO4J_dbms_memory_pagecache_size: 1G
```

### 调试技巧

#### 启用详细日志

```python
# backend/app/core/config.py
LOG_LEVEL = "DEBUG"
```

#### 进入容器调试

```bash
# 进入后端容器
docker-compose exec backend bash

# 查看进程
ps aux

# 查看环境变量
env

# 测试 Python 代码
python -c "from app.core.config import settings; print(settings.DATABASE_URL)"
```

---

## ⚡ 性能优化

### 1. 数据库优化

#### PostgreSQL 优化

```sql
-- 创建索引
CREATE INDEX idx_messages_conversation ON messages(conversation_id);
CREATE INDEX idx_documents_kb ON documents(knowledge_base_id);
CREATE INDEX idx_chunks_document ON chunks(document_id);

-- 配置连接池
ALTER SYSTEM SET max_connections = 100;
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
```

#### Neo4j 优化

```conf
# conf/neo4j.conf
dbms.memory.heap.initial_size=512m
dbms.memory.heap.max_size=2G
dbms.memory.pagecache.size=1g
dbms.connector.bolt.thread_pool_max_size=400
```

### 2. 缓存优化

#### Redis 配置

```conf
# redis.conf
maxmemory 256mb
maxmemory-policy allkeys-lru
save 900 1
save 300 10
save 60 10000
```

### 3. 应用优化

#### 启用 Gzip 压缩

```python
# backend/app/main.py
from fastapi.middleware.gzip import GZipMiddleware

app.add_middleware(GZipMiddleware, minimum_size=1000)
```

#### 配置 CDN

对于静态资源，可以使用 CDN 加速：

```html
<!-- index.html -->
<link rel="stylesheet" href="https://cdn.example.com/styles.css">
<script src="https://cdn.example.com/main.js"></script>
```

### 4. 负载均衡

使用 Nginx 进行负载均衡：

```nginx
upstream backend_servers {
    least_conn;
    server backend1:8000;
    server backend2:8000;
    server backend3:8000;
}

server {
    location /api/ {
        proxy_pass http://backend_servers;
    }
}
```

---

## 🔒 安全加固

### 1. 网络安全

```bash
# 配置防火墙
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow from 192.168.1.0/24 to any port 5432
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
```

### 2. 应用安全

#### 更新依赖

```bash
# 检查过时的包
pip list --outdated
npm outdated

# 更新依赖
pip install --upgrade -r requirements.txt
npm update
```

#### 配置 CORS

```python
# backend/app/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://your-domain.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### 3. 数据加密

```python
# 加密敏感数据
from cryptography.fernet import Fernet

key = Fernet.generate_key()
cipher = Fernet(key)

encrypted = cipher.encrypt(b"sensitive data")
decrypted = cipher.decrypt(encrypted)
```

---

## 📞 技术支持

如遇到部署问题，请：

1. 查看 [常见问题](#故障排查)
2. 检查 [GitHub Issues](https://github.com/yourusername/intelligent-customer-service/issues)
3. 联系技术支持: support@example.com

---

**最后更新**: 2025-01-23
**维护者**: Intelligent Customer Service Team

