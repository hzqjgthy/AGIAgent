#!/bin/bash

# 智能客服系统启动脚本

echo "=========================================="
echo "   智能客服系统 - 启动脚本"
echo "=========================================="
echo ""

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ 错误: Docker未安装，请先安装Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ 错误: Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

echo "✓ Docker环境检查通过"
echo ""

# 创建必要的目录
echo "创建数据目录..."
mkdir -p data/chroma data/graph knowledge_base
echo "✓ 目录创建完成"
echo ""

# 构建和启动服务
echo "启动Docker容器..."
docker-compose up -d --build

echo ""
echo "等待服务启动..."
sleep 5

# 检查服务状态
echo ""
echo "检查服务状态..."
docker-compose ps

echo ""
echo "初始化知识库数据..."
docker-compose exec -T backend python init_data.py

echo ""
echo "=========================================="
echo "   ✓ 系统启动成功！"
echo "=========================================="
echo ""
echo "访问地址："
echo "  前端界面: http://localhost"
echo "  后端API:  http://localhost:8000"
echo "  API文档:  http://localhost:8000/docs"
echo ""
echo "停止服务: docker-compose down"
echo "查看日志: docker-compose logs -f"
echo "=========================================="