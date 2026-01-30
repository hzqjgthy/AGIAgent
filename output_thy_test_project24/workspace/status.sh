#!/bin/bash

# 智能客服系统状态检查脚本

echo "🔍 检查系统状态..."
echo ""

# 检查Docker
echo "📦 Docker状态："
if command -v docker &> /dev/null; then
    echo "   ✅ Docker已安装: $(docker --version)"
else
    echo "   ❌ Docker未安装"
    exit 1
fi

if command -v docker-compose &> /dev/null; then
    echo "   ✅ Docker Compose已安装: $(docker-compose --version)"
else
    echo "   ❌ Docker Compose未安装"
    exit 1
fi

echo ""

# 检查容器状态
echo "🐳 容器状态："
docker-compose -f docker/docker-compose.yml ps

echo ""

# 检查服务健康
echo "💚 健康检查："

# 后端健康检查
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "   ✅ 后端服务正常"
else
    echo "   ❌ 后端服务异常"
fi

# 前端检查
if curl -f http://localhost > /dev/null 2>&1; then
    echo "   ✅ 前端服务正常"
else
    echo "   ❌ 前端服务异常"
fi

# 数据库检查
if docker-compose -f docker/docker-compose.yml exec -T postgres pg_isready -U postgres > /dev/null 2>&1; then
    echo "   ✅ PostgreSQL正常"
else
    echo "   ❌ PostgreSQL异常"
fi

# Neo4j检查
if curl -f http://localhost:7474 > /dev/null 2>&1; then
    echo "   ✅ Neo4j正常"
else
    echo "   ❌ Neo4j异常"
fi

# Redis检查
if docker-compose -f docker/docker-compose.yml exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo "   ✅ Redis正常"
else
    echo "   ❌ Redis异常"
fi

echo ""

# 显示统计信息
echo "📊 系统统计："
docker-compose -f docker/docker-compose.yml exec -T backend python3 -c "
from app.db.database import SessionLocal
from app.models.models import KnowledgeBase, Document, User
db = SessionLocal()
try:
    kb_count = db.query(KnowledgeBase).count()
    doc_count = db.query(Document).count()
    user_count = db.query(User).count()
    print(f'   知识库数量: {kb_count}')
    print(f'   文档数量: {doc_count}')
    print(f'   用户数量: {user_count}')
except Exception as e:
    print(f'   ❌ 统计失败: {e}')
finally:
    db.close()
" 2>/dev/null || echo "   ⚠️  无法获取统计信息"

echo ""

# 显示日志（最后20行）
echo "📝 最近日志（后端）："
docker-compose -f docker/docker-compose.yml logs --tail=10 backend 2>&1 | grep -v "GET /" || echo "   无日志"

echo ""
echo "✅ 状态检查完成"