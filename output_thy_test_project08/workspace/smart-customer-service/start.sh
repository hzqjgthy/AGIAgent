#!/bin/bash

# 智能客服系统 - 快速启动脚本

set -e

echo "==================================="
echo "  智能客服系统 - 快速启动"
echo "==================================="
echo ""

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ 错误: Docker 未安装，请先安装 Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ 错误: Docker Compose 未安装，请先安装 Docker Compose"
    exit 1
fi

echo "✅ Docker 环境检查通过"
echo ""

# 创建环境变量文件
if [ ! -f backend/.env ]; then
    echo "📝 创建环境变量文件..."
    cp backend/.env.example backend/.env
    echo "✅ 已创建 backend/.env 文件"
    echo "⚠️  请根据需要修改 backend/.env 中的配置"
else
    echo "✅ 环境变量文件已存在"
fi

echo ""
echo "🚀 启动服务..."
echo ""

# 启动所有服务
docker-compose up -d

echo ""
echo "⏳ 等待服务启动..."
sleep 10

# 检查服务状态
echo ""
echo "📊 服务状态:"
docker-compose ps

echo ""
echo "==================================="
echo "  ✅ 服务启动完成！"
echo "==================================="
echo ""
echo "📍 访问地址:"
echo "   • 前端界面: http://localhost:3000"
echo "   • 后端API:  http://localhost:8000"
echo "   • API文档:  http://localhost:8000/docs"
echo "   • Neo4j:    http://localhost:7474"
echo ""
echo "📋 常用命令:"
echo "   • 查看日志: docker-compose logs -f"
echo "   • 停止服务: docker-compose down"
echo "   • 重启服务: docker-compose restart"
echo ""
echo "🔑 Neo4j 登录信息:"
echo "   • 用户名: neo4j"
echo "   • 密码:   neo4j_pass"
echo ""