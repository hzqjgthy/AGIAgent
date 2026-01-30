# 智能客服系统 - 部署指南

## 目录
1. [环境要求](#环境要求)
2. [快速部署](#快速部署)
3. [详细配置](#详细配置)
4. [生产环境部署](#生产环境部署)
5. [监控和维护](#监控和维护)
6. [故障排查](#故障排查)

## 环境要求

### 硬件要求
- **CPU**: 2核心以上
- **内存**: 4GB以上
- **磁盘**: 20GB以上可用空间
- **网络**: 稳定的网络连接

### 软件要求
- **Docker**: 20.10.0+
- **Docker Compose**: 2.0.0+
- **Git**: 用于克隆代码（可选）

## 快速部署

### 1. 获取项目代码

```bash
# 如果有Git仓库
git clone https://github.com/your-repo/intelligent-customer-service.git
cd intelligent-customer-service

# 或者直接使用现有代码
cd workspace
```

### 2. 一键启动

```bash
# 构建并启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 3. 验证部署

```bash
# 检查后端健康状态
curl http://localhost:8000/health

# 访问前端界面
# 浏览器打开: http://localhost:3000

# 访问API文档
# 浏览器打开: http://localhost:8000/docs
```

## 详细配置

### 环境变量配置

创建`.env`文件：

```env
# ========== 后端配置 ==========
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
DEBUG=False

# ========== 前端配置 ==========
VITE_API_URL=http://localhost:8000

# ========== 数据库配置 ==========
CHROMA_PERSIST_DIR=/app/data/chroma
GRAPH_PERSIST_DIR=/app/data/graph

# ========== 日志配置 ==========
LOG_LEVEL=INFO
LOG_FILE=/app/logs/app.log

# ========== 性能配置 ==========
MAX_WORKERS=4
REQUEST_TIMEOUT=30
```

### 数据持久化配置

```yaml
# docker-compose.yml中的volumes配置
volumes:
  # 向量数据库数据

  - ./data/chroma:/app/data/chroma
  
  # 知识图谱数据
  - ./data/graph:/app/data/graph
  
  # 上传的文档
  - ./data/uploads:/app/data/uploads
  
  # 日志文件
  - ./logs:/app/logs
```

### 网络配置

```yaml
networks:
  app-network:
    driver: bridge
    ipam:
      config:

        - subnet: 172.20.0.0/16
```

## 生产环境部署

### 1. 使用生产配置

```bash
# 使用生产配置文件
docker-compose -f docker-compose.prod.yml up -d
```

### 2. 配置Nginx反向代理

```nginx
# nginx/nginx.conf
events {
    worker_connections 1024;
}

http {
    upstream backend {
        server backend:8000;
    }
    
    upstream frontend {
        server frontend:80;
    }
    
    server {
        listen 80;
        server_name your-domain.com;
        
        # 前端
        location / {
            proxy_pass http://frontend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
        
        # 后端API
        location /api/ {
            proxy_pass http://backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
        
        # WebSocket支持
        location /ws {
            proxy_pass http://backend;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
        }
    }
}
```

### 3. SSL/TLS配置

```bash
# 生成自签名证书（用于测试）
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx/ssl/private.key \
  -out nginx/ssl/certificate.crt

# 或使用Let's Encrypt（生产环境）
certbot certonly --webroot -w /var/www/html -d your-domain.com
```

### 4. 性能优化

#### 后端优化
```python
# config.py
class Settings:
    # 增加工作进程
    MAX_WORKERS = os.cpu_count() * 2 + 1
    
    # 连接池配置
    DB_POOL_SIZE = 20
    DB_MAX_OVERFLOW = 10
    
    # 缓存配置
    CACHE_TTL = 3600
    ENABLE_CACHE = True
```

#### 前端优化
```javascript
// vite.config.js
export default {
  build: {
    // 代码分割
    rollupOptions: {
      output: {
        manualChunks: {
          'vendor': ['react', 'react-dom'],
          'ui': ['antd']
        }
      }
    },
    // 压缩配置
    minify: 'terser',
    terserOptions: {
      compress: {
        drop_console: true
      }
    }
  }
}
```

### 5. 安全配置

```yaml
# docker-compose.prod.yml
services:
  backend:
    # ... 其他配置
    security_opt:

      - no-new-privileges:true
    read_only: true
    tmpfs:

      - /tmp
    cap_drop:

      - ALL
    cap_add:

      - NET_BIND_SERVICE
```

## 监控和维护

### 1. 健康检查

```bash
# 检查所有服务状态
docker-compose ps

# 检查服务健康
docker-compose exec backend curl http://localhost:8000/health

# 查看资源使用
docker stats
```

### 2. 日志管理

```bash
# 查看实时日志
docker-compose logs -f

# 查看特定服务日志
docker-compose logs -f backend

# 导出日志
docker-compose logs > logs/app.log

# 日志轮转配置
# /etc/logrotate.d/docker-containers
/path/to/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
}
```

### 3. 数据备份

```bash
# 备份脚本
#!/bin/bash
BACKUP_DIR="/backup/$(date +%Y%m%d)"
mkdir -p $BACKUP_DIR

# 备份数据库
docker-compose exec backend \
  python -m scripts.backup_db

# 备份文件数据
cp -r ./data $BACKUP_DIR/

# 压缩备份
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
rm -rf $BACKUP_DIR

# 删除7天前的备份
find /backup -mtime +7 -delete
```

### 4. 更新部署

```bash
# 拉取最新代码
git pull origin main

# 重新构建镜像
docker-compose build

# 零停机部署
docker-compose up -d --no-deps --build backend

# 或使用滚动更新
docker-compose -f docker-compose.prod.yml up -d --scale backend=2
```

## 故障排查

### 常见问题及解决方案

#### 1. 容器无法启动

**症状**：
```bash
docker-compose up
# Error: Cannot start service backend: ...
```

**解决方案**：
```bash
# 检查端口占用
netstat -tunlp | grep :8000

# 检查Docker日志
docker-compose logs backend

# 重新构建
docker-compose build --no-cache
docker-compose up -d
```

#### 2. API请求失败

**症状**：前端显示"网络错误"

**解决方案**：
```bash
# 检查后端是否运行
curl http://localhost:8000/health

# 检查网络连接
docker-compose exec backend ping frontend

# 查看后端日志
docker-compose logs -f backend
```

#### 3. 数据库连接失败

**症状**：后端日志显示数据库错误

**解决方案**：
```bash
# 检查数据目录权限
ls -la ./data

# 修复权限
chmod -R 755 ./data

# 重新初始化数据库
rm -rf ./data/chroma
docker-compose restart backend
```

#### 4. 内存不足

**症状**：容器被系统杀死

**解决方案**：
```bash
# 检查内存使用
docker stats

# 增加Docker内存限制
# Docker Desktop -> Settings -> Resources -> Memory

# 或优化应用配置
# 降低批量处理大小
# 启用数据分片
```

#### 5. 性能问题

**诊断工具**：
```bash
# API响应时间
curl -w "@curl-format.txt" http://localhost:8000/api/v1/stats

# 数据库查询性能
docker-compose exec backend \
  python -m scripts.profile_queries

# 内存分析
docker-compose exec backend \
  python -m memory_profiler main.py
```

### 监控指标

**关键指标**：
- API响应时间 < 500ms
- 错误率 < 1%
- CPU使用率 < 80%
- 内存使用率 < 85%
- 磁盘使用率 < 90%

**监控工具**：
```bash
# Prometheus + Grafana
docker-compose -f docker-compose.monitoring.yml up -d

# 简单健康检查脚本
#!/bin/bash
while true; do
  STATUS=$(curl -s http://localhost:8000/health | jq -r '.status')
  if [ "$STATUS" != "healthy" ]; then
    echo "Service unhealthy: $STATUS"
    # 发送告警
  fi
  sleep 60
done
```

## 扩展和升级

### 水平扩展

```yaml
# docker-compose.scale.yml
services:
  backend:
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '1'
          memory: 2G
```

### 垂直扩展

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
```

### 功能扩展

- 添加新的知识源
- 集成其他LLM模型
- 增加多语言支持
- 实现实时通信

---

**文档版本**: 1.0.0
**最后更新**: 2026-01-26
**维护者**: 开发团队

