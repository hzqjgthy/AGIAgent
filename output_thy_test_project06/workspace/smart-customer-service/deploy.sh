#!/bin/bash

# 智能客服系统部署脚本

set -e

echo "🚀 开始部署智能客服系统..."

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安装，请先安装Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 创建必要的目录
echo "📁 创建必要的目录..."
mkdir -p backend/logs
mkdir -p backend/uploads
mkdir -p frontend/logs

# 复制环境变量文件
if [ ! -f backend/.env ]; then
    echo "📝 创建后端环境变量文件..."
    cp backend/.env.example backend/.env
    echo "⚠️  请编辑 backend/.env 文件，配置您的环境变量"
fi

if [ ! -f frontend/.env.local ]; then
    echo "📝 创建前端环境变量文件..."
    cp frontend/.env.example frontend/.env.local
fi

# 构建并启动服务
echo "🔨 构建Docker镜像..."
docker-compose build

echo "🚀 启动服务..."
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo "📊 检查服务状态..."
docker-compose ps

# 拉取Llama3模型
echo "🤖 拉取Llama3模型（这可能需要几分钟）..."
docker-compose exec -d ollama ollama pull llama3

echo "✅ 部署完成！"
echo ""
echo "📱 访问地址："
echo "  - 前端界面: http://localhost:3000"
echo "  - 后端API: http://localhost:8000"
echo "  - API文档: http://localhost:8000/api/docs"
echo "  - Neo4j浏览器: http://localhost:7474"
echo ""
echo "📝 查看日志: docker-compose logs -f"
echo "🛑 停止服务: docker-compose down"
echo "🔄 重启服务: docker-compose restart"
