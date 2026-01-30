#!/bin/bash

# 智能客服系统启动脚本
# Smart Customer Service System - Startup Script

set -e

echo "=========================================="
echo "🚀 智能客服系统启动中..."
echo "=========================================="

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker 未安装，请先安装 Docker${NC}"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose 未安装，请先安装 Docker Compose${NC}"
    exit 1
fi

# 检查.env文件是否存在
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠️  未找到 .env 文件，从 .env.example 复制...${NC}"
    cp .env.example .env
    echo -e "${GREEN}✅ 已创建 .env 文件，请根据需要修改配置${NC}"
fi

# 创建必要的目录
echo -e "${YELLOW}📁 创建必要的目录...${NC}"
mkdir -p data/uploads
mkdir -p logs
mkdir -p backend/uploads
mkdir -p data/qdrant
mkdir -p data/neo4j
mkdir -p data/postgres

# 检查端口占用
echo -e "${YELLOW}🔍 检查端口占用情况...${NC}"
ports=(3000 8000 5432 7474 7687 6333)
occupied_ports=()

for port in "${ports[@]}"; do
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        occupied_ports+=($port)
    fi
done

if [ ${#occupied_ports[@]} -gt 0 ]; then
    echo -e "${RED}⚠️  以下端口已被占用: ${occupied_ports[*]}${NC}"
    echo -e "${YELLOW}请先停止占用这些端口的服务，或修改 docker-compose.yml 中的端口映射${NC}"
    read -p "是否继续启动？(y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 拉取最新的镜像
echo -e "${YELLOW}📦 拉取最新的 Docker 镜像...${NC}"
docker-compose pull

# 构建并启动服务
echo -e "${YELLOW}🏗️  构建并启动服务...${NC}"
docker-compose up -d --build

# 等待服务启动
echo -e "${YELLOW}⏳ 等待服务启动...${NC}"
sleep 10

# 检查服务状态
echo -e "${YELLOW}🔍 检查服务状态...${NC}"
docker-compose ps

# 显示服务访问地址
echo ""
echo -e "${GREEN}=========================================="
echo "✅ 服务启动成功！"
echo "==========================================${NC}"
echo ""
echo -e "${GREEN}📱 前端界面:${NC}     http://localhost:3000"
echo -e "${GREEN}🔧 后端API:${NC}      http://localhost:8000"
echo -e "${GREEN}📚 API文档:${NC}      http://localhost:8000/docs"
echo -e "${GREEN}🗄️  Neo4j控制台:${NC}  http://localhost:7474"
echo -e "${GREEN}📊 Neo4j Bolt:${NC}   bolt://localhost:7687"
echo -e "${GREEN}🔍 Qdrant控制台:${NC}  http://localhost:6333/dashboard"
echo ""
echo -e "${YELLOW}💡 提示:${NC}"
echo -e "  - 查看日志: ${GREEN}docker-compose logs -f${NC}"
echo -e "  - 停止服务: ${GREEN}./stop.sh${NC}"
echo -e "  - 重启服务: ${GREEN}./restart.sh${NC}"
echo ""

# 显示初始登录信息
echo -e "${YELLOW}👤 首次使用请访问前端界面注册新用户${NC}"
echo ""
echo -e "${GREEN}==========================================${NC}"