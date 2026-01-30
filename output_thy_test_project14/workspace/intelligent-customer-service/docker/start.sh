#!/bin/bash

# 智能客服系统 - 快速启动脚本
# 此脚本将自动配置并启动所有服务

set -e

echo "========================================="
echo "  智能客服系统 - Docker 快速启动"
echo "========================================="
echo ""

# 检查 Docker 是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ 错误: 未检测到 Docker，请先安装 Docker"
    exit 1
fi

# 检查 Docker Compose 是否安装
if ! command -v docker-compose &> /dev/null; then
    echo "❌ 错误: 未检测到 Docker Compose，请先安装 Docker Compose"
    exit 1
fi

echo "✅ Docker 和 Docker Compose 已安装"
echo ""

# 检查 .env 文件是否存在
if [ ! -f .env ]; then
    echo "⚠️  未找到 .env 文件，从 .env.example 复制..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "✅ 已创建 .env 文件"
        echo ""
        echo "📝 请编辑 .env 文件，配置以下必要变量："
        echo "   - OPENAI_API_KEY (必需)"
        echo "   - SECRET_KEY (必需)"
        echo "   - 数据库密码（建议修改默认值）"
        echo ""
        read -p "是否现在编辑 .env 文件？(y/n) " -n 1 -r
        echo ""
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            ${EDITOR:-nano} .env
        fi
    else
        echo "❌ 错误: 未找到 .env.example 文件"
        exit 1
    fi
else
    echo "✅ .env 文件已存在"
fi

echo ""
echo "📦 开始构建和启动服务..."
echo ""

# 停止现有容器（如果有）
echo "🛑 停止现有容器..."
docker-compose down 2&>/dev/null || true

# 构建并启动服务
echo "🚀 启动所有服务（首次启动需要几分钟）..."
docker-compose up -d --build

# 等待服务启动
echo ""
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo ""
echo "🔍 检查服务状态..."
docker-compose ps

echo ""
echo "========================================="
echo "  🎉 服务启动成功！"
echo "========================================="
echo ""
echo "📱 访问地址："
echo "   - 前端应用:     http://localhost:3000"
echo "   - 后端 API:     http://localhost:8000"
echo "   - API 文档:     http://localhost:8000/docs"
echo "   - Neo4j 浏览器: http://localhost:7474"
echo "   - PostgreSQL:   localhost:5432"
echo "   - Redis:        localhost:6379"
echo "   - ChromaDB:     http://localhost:8001"
echo ""
echo "📋 默认登录信息："
echo "   - 用户名: admin"
echo "   - 密码:   admin123"
echo ""
echo "📖 常用命令："
echo "   - 查看日志: docker-compose logs -f [service_name]"
echo "   - 停止服务: docker-compose down"
echo "   - 重启服务: docker-compose restart [service_name]"
echo "   - 进入容器: docker-compose exec backend bash"
echo ""
echo "⚠️  首次使用前请确保："
echo "   1. 已在 .env 文件中配置 OPENAI_API_KEY"
echo "   2. 已设置强密码和密钥"
echo ""
echo "========================================="