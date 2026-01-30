#!/bin/bash

echo "=== 智能客服系统启动脚本 ==="
echo ""

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "错误: Docker未安装，请先安装Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "错误: Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 检查.env文件
if [ ! -f .env ]; then
    echo "警告: .env文件不存在"
    echo "从.env.example创建.env文件..."
    cp .env.example .env
    echo "请编辑.env文件，填入你的API密钥"
    echo "然后重新运行此脚本"
    exit 1
fi

# 创建必要的目录
echo "创建必要的目录..."
mkdir -p backend/uploads
mkdir -p backend/logs
mkdir -p data/postgres
mkdir -p data/redis
mkdir -p data/chroma
mkdir -p data/neo4j

# 设置权限
chmod -R 755 backend/uploads
chmod -R 755 backend/logs

echo "开始构建和启动服务..."
echo ""

# 构建并启动所有服务
docker-compose up -d --build

echo ""
echo "等待服务启动..."
sleep 10

echo ""
echo "=== 服务状态检查 ==="
docker-compose ps

echo ""
echo "=== 服务访问地址 ==="
echo "前端界面: http://localhost"
echo "后端API: http://localhost:8000"
echo "API文档: http://localhost:8000/docs"
echo "Neo4j浏览器: http://localhost:7474 (用户名: neo4j, 密码: neo4j123)"
echo ""

echo "查看日志: docker-compose logs -f"
echo "停止服务: docker-compose down"
echo "重启服务: docker-compose restart"
echo ""
echo "=== 启动完成 ==="