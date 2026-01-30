#!/bin/bash

# 智能客服系统重启脚本
# Smart Customer Service System - Restart Script

set -e

echo "=========================================="
echo "🔄 智能客服系统重启中..."
echo "=========================================="

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 检查Docker是否运行
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker 未运行，无法重启服务${NC}"
    exit 1
fi

# 停止服务
echo -e "${YELLOW}⏹️  停止服务...${NC}"
docker-compose down

# 等待容器完全停止
sleep 3

# 重新构建并启动服务
echo -e "${YELLOW}🏗️  重新构建并启动服务...${NC}"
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
echo "✅ 服务重启成功！"
echo "==========================================${NC}"
echo ""
echo -e "${GREEN}📱 前端界面:${NC}     http://localhost:3000"
echo -e "${GREEN}🔧 后端API:${NC}      http://localhost:8000"
echo -e "${GREEN}📚 API文档:${NC}      http://localhost:8000/docs"
echo -e "${GREEN}🗄️  Neo4j控制台:${NC}  http://localhost:7474"
echo ""
echo -e "${YELLOW}💡 提示:${NC}"
echo -e "  - 查看日志: ${GREEN}docker-compose logs -f${NC}"
echo -e "  - 停止服务: ${GREEN}./stop.sh${NC}"
echo -e "${GREEN}==========================================${NC}"