# 快速启动指南

## 🚀 5分钟快速部署

### 前置要求
- Docker 20.10+
- Docker Compose 2.0+
- 8GB+ 内存
- 20GB+ 磁盘空间

### 快速启动

#### 1. 克隆项目
```bash
git clone <repository-url>
cd intelligent-customer-service
```

#### 2. 配置环境变量
```bash
cp backend/.env.example backend/.env
# 编辑 backend/.env，配置你的OpenAI API密钥
```

#### 3. 一键启动
```bash
chmod +x start.sh stop.sh
./start.sh
```

#### 4. 访问系统
- 前端界面: http://localhost
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs
- Neo4j: http://localhost:7474 (neo4j/neo4j123)

#### 5. 登录系统
- 管理员账户: `admin` / `admin123`
- 或注册新用户

### 功能验证

#### 测试RAG功能
1. 进入"知识库"页面
2. 创建新知识库
3. 上传文档（PDF/TXT/DOCX）
4. 等待文档处理完成
5. 进入"智能对话"页面
6. 开启RAG开关
7. 提问相关问题

#### 测试GraphRAG功能
1. 进入"知识图谱"页面
2. 查看图谱统计
3. 搜索实体
4. 点击节点查看详情

#### 测试管理后台
1. 使用管理员账户登录
2. 进入"管理后台"页面
3. 查看系统统计
4. 管理用户和对话

### 运行测试

```bash
# 完整测试套件
docker-compose exec backend python tests/test_all.py

# 或使用pytest
docker-compose exec backend pytest tests/ -v
```

### 常用命令

```bash
# 启动服务
./start.sh

# 停止服务
./stop.sh

# 查看日志
docker-compose logs -f backend
docker-compose logs -f frontend

# 重启服务
docker-compose restart

# 删除所有数据（危险操作）
docker-compose down -v
```

### 故障排除

#### 服务无法启动
```bash
# 查看详细日志
docker-compose logs backend

# 重新构建
docker-compose up -d --build
```

#### 前端无法连接后端
```bash
# 检查网络
docker network ls
docker network inspect intelligent-cs-network

# 检查后端服务
curl http://localhost:8000/docs
```

#### 数据库连接失败
```bash
# 等待数据库完全启动
docker-compose logs postgres

# 检查数据库状态
docker-compose exec postgres psql -U postgres -d intelligent_cs
```

### 生产部署

#### 安全配置
1. 修改默认密码
2. 配置HTTPS/SSL
3. 设置防火墙规则
4. 启用API速率限制
5. 配置备份策略

#### 性能优化
1. 调整向量检索参数
2. 配置Redis缓存策略
3. 启用CDN加速
4. 负载均衡配置
5. 数据库读写分离

#### 监控告警
1. 配置日志收集
2. 设置性能监控
3. 配置告警通知
4. 定期健康检查

### 技术支持

- 文档: README.md
- API文档: http://localhost:8000/docs
- 问题反馈: GitHub Issues

---

**祝使用愉快！** 🎉

