#!/bin/bash

echo '🚀 智能客服系统 - 启动脚本'
echo '================================'

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo '❌ Docker未安装，请先安装Docker'
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo '❌ Docker Compose未安装，请先安装Docker Compose'
    exit 1
fi

echo '✅ Docker环境检查通过'

# 创建必要的目录
echo '📁 创建必要的目录...'
mkdir -p data/documents
mkdir -p data/chroma
mkdir -p logs
mkdir -p backend/data

# 复制环境变量文件
if [ ! -f .env ]; then
    echo '📝 创建环境变量文件...'
    cp .env.example .env
    echo '⚠️  请修改.env文件中的配置（特别是API密钥）'
fi

# 构建并启动服务
echo '🔨 构建并启动Docker容器...'
docker-compose up -d --build

# 等待服务启动
echo '⏳ 等待服务启动...'
sleep 10

# 检查服务状态
echo ''
echo '📊 服务状态检查:'
docker-compose ps

echo ''
echo '✅ 智能客服系统启动成功！'
echo ''
echo '📍 访问地址:'
echo '  🌐 前端界面: http://localhost'
echo '  🔧 后端API: http://localhost:8000'
echo '  📚 API文档: http://localhost:8000/docs'
echo '  🎯 Neo4j控制台: http://localhost:7474'
echo '  🔍 Qdrant控制台: http://localhost:6333/dashboard'
echo ''
echo '🔐 默认账号:'
echo '  管理员: admin / admin123'
echo '  普通用户: user / user123'
echo ''
echo '📖 查看日志: docker-compose logs -f [service_name]'
echo '🛑 停止服务: ./stop.sh'