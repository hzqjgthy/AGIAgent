#!/bin/bash

# 智能客服系统部署脚本
# 使用方法: ./scripts/deploy.sh [dev|prod]

set -e

ENV=${1:-dev}
PROJECT_NAME="customer-service-system"

echo "🚀 开始部署 $ENV 环境..."

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安装，请先安装Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 检查环境变量文件
if [ ! -f .env ]; then
    echo "⚠️  未找到.env文件，从.env.example复制..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "✅ 已创建.env文件，请编辑并填入正确的配置"
        echo "🔑 特别注意：请设置OPENAI_API_KEY和SECRET_KEY"
        exit 1
    else
        echo "❌ 未找到.env.example文件"
        exit 1
    fi
fi

# 停止现有容器
echo "🛑 停止现有容器..."
docker-compose down

# 构建镜像
echo "🔨 构建Docker镜像..."
if [ "$ENV" = "prod" ]; then
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml build
else
    docker-compose build
fi

# 启动服务
echo "▶️  启动服务..."
if [ "$ENV" = "prod" ]; then
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
else
    docker-compose up -d
fi

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo "📊 检查服务状态..."
docker-compose ps

# 健康检查
echo "🏥 执行健康检查..."
if curl -f http://localhost:8000/health &> /dev/null; then
    echo "✅ 后端服务健康检查通过"
else
    echo "⚠️  后端服务健康检查失败"
fi

if curl -f http://localhost:3000 &> /dev/null; then
    echo "✅ 前端服务健康检查通过"
else
    echo "⏳ 前端服务可能还在启动中..."
fi

echo ""
echo "🎉 部署完成！"
echo ""
echo "📝 服务访问地址："
echo "   - 前端: http://localhost:3000"
echo "   - 后端API: http://localhost:8000"
echo "   - API文档: http://localhost:8000/docs"
echo "   - Neo4j: http://localhost:7474 (neo4j/password)"
echo ""
echo "📋 常用命令："
echo "   - 查看日志: docker-compose logs -f"
echo "   - 停止服务: docker-compose down"
echo "   - 重启服务: docker-compose restart"
echo "   - 查看状态: docker-compose ps"
echo ""