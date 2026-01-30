#!/bin/bash

# 智能客服系统启动脚本

set -e

echo "🚀 启动智能客服系统..."
echo ""

# 检查 Docker 是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ 错误：未安装 Docker，请先安装 Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ 错误：未安装 Docker Compose，请先安装 Docker Compose"
    exit 1
fi

# 检查 .env 文件
if [ ! -f .env ]; then
    echo "⚠️  未找到 .env 文件，从 .env.example 复制..."
    cp .env.example .env
    echo "📝 请编辑 .env 文件，填入正确的配置（特别是 OPENAI_API_KEY）"
    echo "⚠️  重要：必须配置有效的 OpenAI API Key 才能使用 LLM 功能"
    read -p "按 Enter 继续..."
fi

# 创建必要的目录
echo "📁 创建必要的目录..."
mkdir -p uploads
mkdir -p logs
mkdir -p data/postgres
mkdir -p data/neo4j

# 停止旧容器
echo "🛑 停止旧容器..."
docker-compose -f docker/docker-compose.yml down 2>/dev/null || true

# 构建并启动服务
echo "🔨 构建并启动服务..."
docker-compose -f docker/docker-compose.yml up -d --build

# 等待服务启动
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo ""
echo "📊 服务状态："
docker-compose -f docker/docker-compose.yml ps

# 显示访问信息
echo ""
echo "✅ 系统启动完成！"
echo ""
echo "🌐 访问地址："
echo "   前端界面: http://localhost"
echo "   后端API:  http://localhost:8000"
echo "   API文档:  http://localhost:8000/docs"
echo "   Neo4j:    http://localhost:7474 (neo4j/neo4j)"
echo ""
echo "📋 查看日志："
echo "   docker-compose -f docker/docker-compose.yml logs -f"
echo ""
echo "🛑 停止服务："
echo "   docker-compose -f docker/docker-compose.yml down"
echo ""
echo "✨ 现在可以访问 http://localhost 开始使用智能客服系统了！"