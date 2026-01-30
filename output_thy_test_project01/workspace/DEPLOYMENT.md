# 部署指南 - Deployment Guide

本文档详细说明如何在不同环境中部署智能客服系统。

## 目录
- [生产环境部署](#生产环境部署)
- [开发环境部署](#开发环境部署)
- [云平台部署](#云平台部署)
- [监控和维护](#监控和维护)

## 生产环境部署

### 前置要求
- Docker 20.10+
- Docker Compose 2.0+
- 至少4GB内存
- 20GB可用磁盘空间
- OpenAI API Key

### 部署步骤

#### 1. 准备服务器

```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 安装Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 验证安装
docker --version
docker-compose --version
```

#### 2. 配置环境变量

```bash
# 克隆代码
git clone https://github.com/yourusername/customer-service-system.git
cd customer-service-system

# 复制环境配置
cp .env.example .env

# 编辑配置文件
nano .env
```

**必须修改的配置：**
```bash
# 生成强密码
SECRET_KEY=$(openssl rand -hex 32)
POSTGRES_PASSWORD=$(openssl rand -hex 16)
NEO4J_PASSWORD=$(openssl rand -hex 16)

# 在.env中设置
SECRET_KEY=your-generated-secret-key
DATABASE_URL=postgresql://admin:${POSTGRES_PASSWORD}@postgres:5432/customer_service
NEO4J_PASSWORD=${NEO4J_PASSWORD}
OPENAI_API_KEY=sk-your-actual-openai-key
```

#### 3. 配置SSL/HTTPS（推荐）

使用Let's Encrypt获取免费SSL证书：

```bash
# 安装certbot
sudo apt install certbot python3-certbot-nginx -y

# 获取证书
sudo certbot --nginx -d yourdomain.com

# 自动续期
sudo crontab -e
# 添加以下行
0 0 * * * certbot renew --quiet
```

#### 4. 启动服务

```bash
# 构建镜像
docker-compose build

# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 检查服务状态
docker-compose ps
```

#### 5. 初始化数据库

```bash
# 进入后端容器
docker-compose exec backend bash

# 运行数据库迁移
alembic upgrade head

# 创建初始管理员账号
python -c "
from app.database import SessionLocal
from app.models.user import User
from app.core.security import get_password_hash

db = SessionLocal()
admin = User(
    username='admin',
    email='admin@yourcompany.com',
    hashed_password=get_password_hash('your-strong-password'),
    is_active=True,
    is_superuser=True
)
db.add(admin)
db.commit()
print('Admin user created successfully')
"

exit
```

#### 6. 验证部署

```bash
# 测试后端API
curl https://yourdomain.com/api/health

# 测试前端访问
curl -I https://yourdomain.com

# 查看所有服务状态
docker-compose ps
```

## 开发环境部署

### 本地开发

#### 1. 后端开发

```bash
# 进入后端目录
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 安装开发依赖
pip install pytest pytest-cov black flake8 mypy

# 配置本地数据库
export DATABASE_URL="postgresql://admin:admin123@localhost:5432/customer_service_dev"

# 运行开发服务器
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 2. 前端开发

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build

# 预览生产构建
npm run preview
```

#### 3. 启动本地依赖服务

```bash
# 只启动数据库服务
docker-compose up -d postgres milvus neo4j redis

# 查看服务日志
docker-compose logs -f postgres
```

### 代码规范

#### 后端代码规范

```bash
# 代码格式化
black app/

# 代码检查
flake8 app/

# 类型检查
mypy app/

# 运行测试
pytest tests/ -v

# 生成测试覆盖率报告
pytest --cov=app tests/ --cov-report=html
```

#### 前端代码规范

```bash
# 代码格式化
npm run format

# 代码检查
npm run lint

# 类型检查
npm run type-check

# 运行单元测试
npm test

# 运行E2E测试
npm run test:e2e
```

## 云平台部署

### AWS部署

#### 使用ECS和RDS

1. **创建RDS PostgreSQL实例**
```bash
aws rds create-db-instance \
    --db-instance-identifier customer-service-db \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --master-username admin \
    --master-user-password your-password \
    --allocated-storage 20
```

2. **创建ECS集群**
```bash
aws ecs create-cluster --cluster-name customer-service
```

3. **创建ECR仓库**
```bash
aws ecr create-repository --repository-name customer-service-backend
aws ecr create-repository --repository-name customer-service-frontend
```

4. **推送镜像到ECR**
```bash
# 登录ECR
aws ecr get-login-password --region us-east-1 | \
    docker login --username AWS --password-stdin \
    123456789.dkr.ecr.us-east-1.amazonaws.com

# 标记镜像
docker tag customer-service-backend:latest \
    123456789.dkr.ecr.us-east-1.amazonaws.com/customer-service-backend:latest

# 推送镜像
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/customer-service-backend:latest
```

### Google Cloud部署

#### 使用Cloud Run

```bash
# 启用必要的API
gcloud services enable \
    cloudbuild.googleapis.com \
    run.googleapis.com \
    sql-component.googleapis.com

# 创建Cloud SQL实例
gcloud sql instances create customer-service-db \
    --tier=db-f1-micro \
    --region=us-central1 \
    --database-version=POSTGRES_15

# 部署后端服务
gcloud run deploy customer-service-backend \
    --image gcr.io/your-project/customer-service-backend \
    --platform managed \
    --region us-central1 \
    --allow-unauthenticated \
    --set-env-vars DATABASE_URL=your-db-connection-string

# 部署前端服务
gcloud run deploy customer-service-frontend \
    --source frontend/ \
    --platform managed \
    --region us-central1
```

### Azure部署

#### 使用Container Instances

```bash
# 创建资源组
az group create --name customer-service-rg --location eastus

# 创建容器注册表
az acr create --resource-group customer-service-rg \
    --name customerServiceRegistry --sku Basic

# 构建并推送镜像
az acr build --registry customerServiceRegistry \
    --image customer-service-backend .

# 部署容器实例
az container create --resource-group customer-service-rg \
    --name customer-service-backend \
    --image customerServiceRegistry.azurecr.io/customer-service-backend \
    --dns-name-label customer-service-unique \
    --ports 80 443
```

## 监控和维护

### 日志管理

#### 查看日志

```bash
# 查看所有服务日志
docker-compose logs

# 查看特定服务日志
docker-compose logs backend
docker-compose logs frontend

# 实时查看日志
docker-compose logs -f backend

# 查看最近100行日志
docker-compose logs --tail=100 backend
```

#### 日志聚合

使用ELK Stack或Loki进行日志聚合：

```yaml
# docker-compose.yml 添加
services:
  elasticsearch:
    image: elasticsearch:8.0.0
    environment:

      - discovery.type=single-node
    volumes:

      - es_data:/usr/share/elasticsearch/data

  logstash:
    image: logstash:8.0.0
    volumes:

      - ./logstash/pipeline:/usr/share/logstash/pipeline

  kibana:
    image: kibana:8.0.0
    ports:

      - "5601:5601"
```

### 性能监控

#### Prometheus + Grafana

```yaml
# 添加到docker-compose.yml
services:
  prometheus:
    image: prom/prometheus
    volumes:

      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    ports:

      - "9090:9090"

  grafana:
    image: grafana/grafana
    volumes:

      - grafana_data:/var/lib/grafana
    ports:

      - "3001:3000"
```

#### 应用性能监控

在后端添加监控中间件：

```python
# app/monitoring.py
from prometheus_client import Counter, Histogram, generate_latest

request_count = Counter('http_requests_total', 'Total requests')
request_duration = Histogram('http_request_duration_seconds', 'Request duration')

@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    request_count.inc()
    start_time = time.time()
    response = await call_next(request)
    duration = time.time() - start_time
    request_duration.observe(duration)
    return response
```

### 备份策略

#### 数据库备份

```bash
# PostgreSQL备份脚本
#!/bin/bash
BACKUP_DIR="/backups/postgres"
DATE=$(date +%Y%m%d_%H%M%S)

docker-compose exec -T postgres pg_dump -U admin customer_service | \
    gzip > "${BACKUP_DIR}/backup_${DATE}.sql.gz"

# 保留最近7天的备份
find ${BACKUP_DIR} -name "backup_*.sql.gz" -mtime +7 -delete
```

#### 向量数据库备份

```bash
# Milvus备份
docker-compose exec milvus milvus-cli \
    -c 'collection_name' \
    -c 'export /backups/milvus'
```

### 更新和升级

#### 零停机更新

```bash
# 1. 拉取最新代码
git pull origin main

# 2. 构建新镜像
docker-compose build

# 3. 启动新容器（保持旧容器运行）
docker-compose up -d --no-deps --build backend

# 4. 等待新容器健康检查通过
sleep 30

# 5. 停止旧容器
docker-compose up -d

# 6. 清理旧镜像
docker image prune -f
```

#### 数据库迁移

```bash
# 1. 备份数据库
./scripts/backup_db.sh

# 2. 运行迁移
docker-compose exec backend alembic upgrade head

# 3. 验证迁移
docker-compose exec backend python -c "from app.database import engine; print('OK')"
```

### 故障排查

#### 常见问题

**服务无法启动**
```bash
# 检查端口占用
netstat -tulpn | grep :8000

# 检查磁盘空间
df -h

# 检查内存使用
free -h

# 查看容器日志
docker-compose logs backend
```

**数据库连接失败**
```bash
# 测试数据库连接
docker-compose exec postgres psql -U admin -d customer_service -c "SELECT 1;"

# 检查数据库是否运行
docker-compose ps postgres
```

**向量检索慢**
```bash
# 检查Milvus状态
docker-compose exec milvus milvus-cli show collections

# 重建索引
docker-compose exec backend python -c "
from app.services.vector_store import VectorStore
vs = VectorStore()
vs.rebuild_index()
"
```

### 安全加固

#### 防火墙配置

```bash
# 只开放必要端口
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 22/tcp
sudo ufw enable
```

#### 速率限制

在Nginx中配置速率限制：

```nginx
# frontend/nginx.conf
http {
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=10r/s;
    
    server {
        location /api/ {
            limit_req zone=api_limit burst=20 nodelay;
            proxy_pass http://backend:8000/;
        }
    }
}
```

#### 安全扫描

```bash
# 扫描镜像漏洞
docker scan customer-service-backend:latest

# Python依赖安全检查
pip install safety
safety check

# NPM依赖审计
npm audit
npm audit fix
```

## 扩展和优化

### 水平扩展

```yaml
# docker-compose.yml - 扩展后端服务
services:
  backend:
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '1'
          memory: 1G
```

### 负载均衡

使用Nginx作为负载均衡器：

```nginx
upstream backend {
    least_conn;
    server backend1:8000;
    server backend2:8000;
    server backend3:8000;
}

server {
    location /api/ {
        proxy_pass http://backend;
    }
}
```

### 缓存优化

```python
# 添加Redis缓存
from functools import lru_cache
from app.core.cache import cache_manager

@cache_manager.cache(ttl=3600)
async def get_knowledge_base(kb_id: int):
    return await db.query(KnowledgeBase).filter(KnowledgeBase.id == kb_id).first()
```

## 成本优化

### 资源优化

1. **使用 Spot Instances** - AWS EC2 Spot实例可节省高达90%成本
2. **自动伸缩** - 根据负载自动调整实例数量
3. **预留实例** - 长期工作负载使用预留实例
4. **存储优化** - 使用S3 Intelligent-Tiering

### 监控成本

```bash
# AWS成本监控
aws ce get-cost-and-usage \
    --time-range Start=2024-01-01,End=2024-01-31 \
    --granularity MONTHLY \
    --metrics BlendedCost
```

---

## 获取帮助

如果遇到部署问题：

1. 查看日志：`docker-compose logs -f`
2. 检查配置：确保`.env`文件正确配置
3. 查看文档：[README.md](README.md)
4. 提交问题：[GitHub Issues](https://github.com/yourusername/customer-service-system/issues)

祝部署顺利！🚀

