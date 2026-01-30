#!/bin/bash

# 智能客服系统 - 部署脚本
# 用于一键部署整个系统

set -e

echo "================================"
echo "智能客服系统 - 自动部署脚本"
echo "================================"

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 检查Docker是否安装
check_docker() {
    echo -e "${YELLOW}检查Docker环境...${NC}"
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}错误: Docker未安装${NC}"
        exit 1
    fi
    if ! command -v docker-compose &> /dev/null; then
        echo -e "${RED}错误: Docker Compose未安装${NC}"
        exit 1
    fi
    echo -e "${GREEN}✓ Docker环境检查通过${NC}"
}

# 检查环境变量
check_env() {
    echo -e "${YELLOW}检查环境变量配置...${NC}"
    if [ ! -f "backend/.env" ]; then
        echo "创建后端环境变量文件..."
        cp backend/.env.example backend/.env
        echo -e "${YELLOW}警告: 请编辑 backend/.env 文件，设置 OPENAI_API_KEY${NC}"
    fi
    if [ ! -f "frontend/.env" ]; then
        echo "创建前端环境变量文件..."
        cp frontend/.env.example frontend/.env
    fi
    echo -e "${GREEN}✓ 环境变量配置完成${NC}"
}

# 构建镜像
build_images() {
    echo -e "${YELLOW}构建Docker镜像...${NC}"
    docker-compose build
    echo -e "${GREEN}✓ 镜像构建完成${NC}"
}

# 启动服务
start_services() {
    echo -e "${YELLOW}启动服务...${NC}"
    docker-compose up -d
    
    echo -e "${YELLOW}等待服务启动...${NC}"
    sleep 10
    
    # 检查服务状态
    echo -e "${YELLOW}检查服务状态...${NC}"
    docker-compose ps
}

# 初始化数据库
init_database() {
    echo -e "${YELLOW}初始化数据库...${NC}"
    docker-compose exec backend python -c "from app.database.connection import engine; from app.models.database import Base; Base.metadata.create_all(bind=engine)"
    echo -e "${GREEN}✓ 数据库初始化完成${NC}"
}

# 显示访问信息
show_info() {
    echo ""
    echo "================================"
    echo -e "${GREEN}部署完成！${NC}"
    echo "================================"
    echo ""
    echo "访问地址:"
    echo "  前端界面: http://localhost:3000"
    echo "  后端API:  http://localhost:8000"
    echo "  API文档:  http://localhost:8000/docs"
    echo "  Neo4j:    http://localhost:7474"
    echo ""
    echo "常用命令:"
    echo "  查看日志: docker-compose logs -f"
    echo "  停止服务: docker-compose down"
    echo "  重启服务: docker-compose restart"
    echo ""
}

# 主流程
main() {
    check_docker
    check_env
    build_images
    start_services
    init_database
    show_info
}

# 执行主流程
main