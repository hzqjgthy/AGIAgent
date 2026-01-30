#!/bin/bash

# 智能客服系统停止脚本
# Intelligent Customer Service System Stop Script

set -e

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo "=========================================="
echo "  智能客服系统 - 停止脚本"
echo "=========================================="
echo ""

# 停止所有服务
echo -e "${YELLOW}停止所有服务...${NC}"
docker-compose down

echo ""
echo -e "${GREEN}✓ 所有服务已停止${NC}"
echo ""
echo "如需删除所有数据卷，请运行:"
echo "  docker-compose down -v"
echo ""
echo "=========================================="