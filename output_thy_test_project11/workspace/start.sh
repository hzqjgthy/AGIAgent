#!/bin/bash

# 智能客服系统启动脚本

set -e

echo "🚀 智能客服系统 - 启动脚本"
echo "================================"

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ 错误: Docker 未安装，请先安装 Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ 错误: Docker Compose 未安装，请先安装 Docker Compose"
    exit 1
fi

# 检查环境变量文件
if [ ! -f .env ]; then
    echo "📝 创建环境变量文件..."
    cp .env.example .env
    echo "⚠️  请编辑 .env 文件，配置必要的环境变量（如 OPENAI_API_KEY）"
    echo "按回车继续..."
    read
fi

# 创建必要的目录
echo "📁 创建必要的目录..."
mkdir -p backend/uploads
mkdir -p backend/chroma_db
mkdir -p backend/logs

# 构建并启动服务
echo "🐳 构建Docker镜像..."
docker-compose build

echo "🚀 启动服务..."
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo ""
echo "✅ 服务状态："
docker-compose ps

echo ""
echo "🎉 智能客服系统启动成功！"
echo ""
echo "📖 访问地址："
echo "   - 前端: http://localhost"
echo "   - 后端API: http://localhost:8000"
echo "   - API文档: http://localhost:8000/docs"
echo "   - Neo4j: http://localhost:7474 (用户名: neo4j, 密码: password123)"
echo ""
echo "📝 查看日志: docker-compose logs -f [service-name]"
echo "🛑 停止服务: ./stop.sh"
echo ""
