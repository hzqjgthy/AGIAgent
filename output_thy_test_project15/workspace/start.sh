#!/bin/bash

# 智能客服系统启动脚本
# Intelligent Customer Service System Startup Script

set -e

echo "=========================================="
echo "  智能客服系统 - 一键启动脚本"
echo "  Intelligent Customer Service System"
echo "=========================================="
echo ""

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo -e "${RED}错误: Docker未安装，请先安装Docker${NC}"
    exit 1
fi

# 检查Docker Compose是否安装
if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}错误: Docker Compose未安装，请先安装Docker Compose${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Docker环境检查通过${NC}"
echo ""

# 检查.env文件
if [ ! -f "backend/.env" ]; then
    echo -e "${YELLOW}警告: backend/.env文件不存在，从示例文件创建...${NC}"
    cp backend/.env.example backend/.env
    echo -e "${YELLOW}请编辑backend/.env文件，配置您的API密钥${NC}"
    echo ""
fi

# 创建必要的目录
echo -e "${GREEN}创建数据目录...${NC}"
mkdir -p data/postgres
mkdir -p data/redis
mkdir -p data/neo4j
mkdir -p data/chroma
mkdir -p logs
echo -e "${GREEN}✓ 数据目录创建完成${NC}"
echo ""

# 停止现有容器
echo -e "${YELLOW}停止现有容器...${NC}"
docker-compose down 2>/dev/null || true
echo -e "${GREEN}✓ 容器已停止${NC}"
echo ""

# 构建并启动服务
echo -e "${GREEN}构建并启动服务...${NC}"
echo "这可能需要几分钟时间，请耐心等待..."
echo ""

docker-compose up -d --build

# 等待服务启动
echo ""
echo -e "${YELLOW}等待服务启动...${NC}"
sleep 10

# 检查服务状态
echo ""
echo -e "${GREEN}检查服务状态...${NC}"
docker-compose ps

echo ""
echo "=========================================="
echo -e "${GREEN}✓ 系统启动完成！${NC}"
echo "=========================================="
echo ""
echo "服务访问地址:"
echo "  • 前端界面:  http://localhost"
echo "  • 后端API:   http://localhost:8000"
echo "  • API文档:   http://localhost:8000/docs"
echo "  • Neo4j:     http://localhost:7474"
echo "  • Chroma:    http://localhost:8001"
echo ""
echo "默认账户:"
echo "  • 管理员:    admin / admin123"
echo ""
echo "常用命令:"
echo "  • 查看日志:  docker-compose logs -f [service]"
echo "  • 停止服务:  docker-compose down"
echo "  • 重启服务:  docker-compose restart"
echo "  • 运行测试:  docker-compose exec backend python tests/test_all.py"
echo ""
echo "=========================================="