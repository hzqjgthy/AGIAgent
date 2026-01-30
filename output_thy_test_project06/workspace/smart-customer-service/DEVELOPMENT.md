
```json
{
  "answer": "AI生成的答案",
  "sources": [
    {
      "content": "相关文档片段",
      "metadata": {
        "source": "文档名称",
        "page": 1
      }
    }
  ],
  "conversation_id": "会话ID",
  "graph_data": {
    "entities": ["实体1", "实体2"],
    "relationships": ["关系1", "关系2"]
  }
}
```

#### WebSocket连接
```javascript
const ws = new WebSocket('ws://localhost:8000/api/chat/ws?token=xxx');

ws.onopen = () => {
  ws.send(JSON.stringify({
    type: 'query',
    query: '用户问题',
    use_graph: true
  }));
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  if (data.type === 'token') {
    // 处理流式token
    console.log(data.content);
  }
};
```

---

## 测试指南

### 后端测试

#### 运行所有测试
```bash
cd backend
pytest tests/ -v
```

#### 运行特定测试
```bash
# 测试认证模块
pytest tests/test_auth.py -v

# 测试聊天模块
pytest tests/test_chat.py -v

# 测试文档模块
pytest tests/test_documents.py -v
```

#### 生成覆盖率报告
```bash
pytest tests/ --cov=app --cov-report=html
# 查看报告
open htmlcov/index.html
```

### 前端测试

#### 运行测试
```bash
cd frontend
npm test
```

#### 运行测试并生成覆盖率
```bash
npm run test:coverage
```

### 集成测试

#### 测试完整流程
```bash
# 1. 启动所有服务
docker-compose up -d

# 2. 等待服务就绪
sleep 10

# 3. 运行健康检查
curl http://localhost:8000/api/health

# 4. 测试用户注册
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"test","email":"test@example.com","password":"test123"}'

# 5. 测试用户登录
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"test","password":"test123"}'
```

---

## Docker部署

### 快速启动

```bash
# 克隆项目
git clone <repository_url>
cd smart-customer-service

# 配置环境变量
cp .env.example .env
# 编辑.env文件

# 一键启动
./deploy.sh
```

### 手动部署

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down

# 清理数据
docker-compose down -v
```

### 服务端口

- 前端: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/api/docs
- PostgreSQL: localhost:5432
- Neo4j: http://localhost:7474
- Redis: localhost:6379

---

## 常见问题

### 1. 数据库连接失败

**问题**: `psycopg2.OperationalError: could not connect to server`

**解决方案**:
- 检查PostgreSQL容器是否运行: `docker ps | grep postgres`
- 检查环境变量配置
- 等待数据库完全启动: `docker-compose logs postgres`

### 2. Neo4j连接超时

**问题**: `ServiceUnavailable: Failed to establish connection`

**解决方案**:
- 确保Neo4j容器已启动
- 检查Neo4j bolt端口(7687)是否开放
- 验证NEO4J_URI配置正确

### 3. 前端无法连接后端

**问题**: `Network Error` 或 `CORS Error`

**解决方案**:
- 检查后端是否运行在8000端口
- 验证CORS配置
- 确认前端API_URL配置正确

### 4. 向量数据库错误

**问题**: `ChromaDB initialization failed`

**解决方案**:
- 检查ChromaDB持久化目录权限
- 清空旧数据: `rm -rf backend/data/chromadb`
- 重启服务

### 5. LLM响应慢

**问题**: API响应时间过长

**解决方案**:
- 使用更小的模型
- 启用流式响应
- 增加Redis缓存
- 优化检索上下文长度

### 6. 内存不足

**问题**: `OutOfMemoryError`

**解决方案**:
- 限制并发请求数
- 减少向量维度
- 使用批量处理
- 增加Docker内存限制

---

## 性能优化建议

### 1. 数据库优化
- 为常用查询字段添加索引
- 使用连接池管理数据库连接
- 定期清理过期数据

### 2. 缓存策略
- 使用Redis缓存热点数据
- 实现查询结果缓存
- 配置合理的缓存过期时间

### 3. 向量检索优化
- 调整chunk大小(建议512-1024)
- 选择合适的embedding模型
- 使用近似搜索提高速度

### 4. 前端优化
- 实现虚拟滚动处理长对话
- 使用懒加载减少首屏时间
- 启用代码分割

---

## 安全建议

1. **密钥管理**: 使用环境变量存储敏感信息
2. **HTTPS**: 生产环境必须使用HTTPS
3. **限流**: 实现API限流防止滥用
4. **输入验证**: 严格验证所有用户输入
5. **定期更新**: 保持依赖包最新版本

---

## 贡献指南

1. Fork项目
2. 创建功能分支: `git checkout -b feature/AmazingFeature`
3. 提交更改: `git commit -m 'Add some AmazingFeature'`
4. 推送分支: `git push origin feature/AmazingFeature`
5. 提交Pull Request

---

## 许可证

MIT License

---

## 联系方式

- 项目主页: [GitHub Repository]
- 问题反馈: [Issues]
- 文档: [Wiki]

---

**祝您开发愉快！** 🚀
