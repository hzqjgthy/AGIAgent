#!/bin/bash

echo "🚀 启动智能客服系统..."

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安装，请先安装Docker"
    exit 1
fi

# 检查docker-compose是否安装
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 进入docker目录
cd docker

# 创建必要的目录
mkdir -p uploads chroma_db documents logs

# 启动服务
echo "📦 启动Docker容器..."
docker-compose up -d

echo ""
echo "✅ 服务启动完成！"
echo ""
echo "🌐 访问地址："
echo "  - 前端: http://localhost:3000"
echo "  - 后端API: http://localhost:8000"
echo "  - API文档: http://localhost:8000/api/docs"
echo "  - Neo4j: http://localhost:7474 (用户名: neo4j, 密码: password)"
echo ""
echo "📊 查看日志: cd docker && docker-compose logs -f"
echo "🛑 停止服务: cd docker && docker-compose down"
