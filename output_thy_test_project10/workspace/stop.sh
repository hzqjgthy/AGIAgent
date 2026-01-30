#!/bin/bash

# 智能客服系统停止脚本
# Smart Customer Service System - Stop Script

set -e

echo "=========================================="
echo "🛑 智能客服系统停止中..."
echo "=========================================="

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 检查Docker是否运行
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker 未运行，无法停止服务${NC}"
    exit 1
fi

# 停止所有服务
echo -e "${YELLOW}⏹️  停止所有服务...${NC}"
docker-compose down

# 询问是否删除数据卷
echo ""
read -p "是否删除数据卷（这将清除所有数据）？(y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo -e "${YELLOW}🗑️  删除数据卷...${NC}"
    docker-compose down -v
    echo -e "${GREEN}✅ 数据卷已删除${NC}"
else
    echo -e "${YELLOW}ℹ️  数据卷已保留${NC}"
fi

echo ""
echo -e "${GREEN}=========================================="
echo "✅ 服务已成功停止！"
echo "==========================================${NC}"
echo ""
echo -e "${YELLOW}💡 提示:${NC}"
echo -e "  - 重新启动: ${GREEN}./start.sh${NC}"
echo -e "  - 查看容器: ${GREEN}docker ps -a${NC}"
echo ""