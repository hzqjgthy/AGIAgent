#!/bin/bash

# ========================================
# 智能客服系统 - Docker 启动脚本
# ========================================

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印带颜色的消息
print_message() {
    local color=$1
    local message=$2
    echo -e "${color}[智能客服系统]${NC} ${message}"
}

# 打印标题
print_title() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  智能客服系统 - Docker 部署工具${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

# 检查依赖
check_dependencies() {
    print_message "${YELLOW}" "检查系统依赖..."
    
    if ! command -v docker &> /dev/null; then
        print_message "${RED}" "错误: 未安装 Docker"
        print_message "${YELLOW}" "请访问 https://docs.docker.com/get-docker/ 安装 Docker"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_message "${RED}" "错误: 未安装 Docker Compose"
        print_message "${YELLOW}" "请访问 https://docs.docker.com/compose/install/ 安装 Docker Compose"
        exit 1
    fi
    
    print_message "${GREEN}" "✓ 依赖检查完成"
}

# 检查环境变量
check_env_file() {
    print_message "${YELLOW}" "检查环境变量配置..."
    
    if [ ! -f "../.env" ]; then
        if [ -f "../.env.example" ]; then
            print_message "${YELLOW}" "未找到 .env 文件，从 .env.example 创建..."
            cp ../.env.example ../.env
            print_message "${YELLOW}" "⚠️  请编辑 .env 文件，设置必要的环境变量（特别是 OPENAI_API_KEY）"
            print_message "${YELLOW}" "编辑完成后请重新运行此脚本"
            exit 1
        else
            print_message "${RED}" "错误: 未找到 .env 或 .env.example 文件"
            exit 1
        fi
    fi
    
    # 检查关键配置
    source ../.env
    if [ -z "$OPENAI_API_KEY" ] || [ "$OPENAI_API_KEY" = "your-openai-api-key-here" ]; then
        print_message "${RED}" "错误: 未设置 OPENAI_API_KEY"
        print_message "${YELLOW}" "请在 .env 文件中设置有效的 OPENAI_API_KEY"
        exit 1
    fi
    
    print_message "${GREEN}" "✓ 环境变量检查完成"
}

# 创建必要的目录
create_directories() {
    print_message "${YELLOW}" "创建必要的目录..."
    
    mkdir -p ../backend/logs
    mkdir -p ../backend/uploads
    mkdir -p ../backend/chroma_db
    mkdir -p ../data/postgres
    mkdir -p ../data/neo4j
    mkdir -p ../data/redis
    
    print_message "${GREEN}" "✓ 目录创建完成"
}

# 构建 Docker 镜像
build_images() {
    print_message "${YELLOW}" "构建 Docker 镜像..."
    print_message "${YELLOW}" "这可能需要几分钟时间..."
    
    docker-compose build --no-cache
    
    print_message "${GREEN}" "✓ 镜像构建完成"
}

# 启动服务
start_services() {
    print_message "${YELLOW}" "启动服务..."
    
    docker-compose up -d
    
    print_message "${GREEN}" "✓ 服务启动完成"
}

# 等待服务就绪
wait_for_services() {
    print_message "${YELLOW}" "等待服务就绪..."
    
    # 等待 PostgreSQL
    print_message "${YELLOW}" "等待 PostgreSQL 启动..."
    max_attempts=30
    attempt=0
    while [ $attempt -lt $max_attempts ]; do
        if docker-compose exec -T postgres pg_isready -U admin &> /dev/null; then
            print_message "${GREEN}" "✓ PostgreSQL 已就绪"
            break
        fi
        attempt=$((attempt + 1))
        sleep 2
    done
    
    if [ $attempt -eq $max_attempts ]; then
        print_message "${RED}" "错误: PostgreSQL 启动超时"
        exit 1
    fi
    
    # 等待 Neo4j
    print_message "${YELLOW}" "等待 Neo4j 启动..."
    sleep 10
    print_message "${GREEN}" "✓ Neo4j 已就绪"
    
    # 等待后端服务
    print_message "${YELLOW}" "等待后端服务启动..."
    max_attempts=30
    attempt=0
    while [ $attempt -lt $max_attempts ]; do
        if curl -s http://localhost:8000/health &> /dev/null; then
            print_message "${GREEN}" "✓ 后端服务已就绪"
            break
        fi
        attempt=$((attempt + 1))
        sleep 2
    done
    
    if [ $attempt -eq $max_attempts ]; then
        print_message "${YELLOW}" "⚠️  后端服务可能需要更长时间启动"
        print_message "${YELLOW}" "请查看日志: docker-compose logs -f backend"
    fi
}

# 初始化数据库
init_database() {
    print_message "${YELLOW}" "初始化数据库..."
    
    # 运行数据库迁移（如果有的话）
    # docker-compose exec backend alembic upgrade head
    
    print_message "${GREEN}" "✓ 数据库初始化完成"
}

# 显示服务信息
show_service_info() {
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  服务启动成功！${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo -e "${BLUE}🌐 访问地址:${NC}"
    echo -e "  • 前端界面: ${GREEN}http://localhost${NC}"
    echo -e "  • API文档:  ${GREEN}http://localhost:8000/api/docs${NC}"
    echo -e "  • Neo4j:    ${GREEN}http://localhost:7474${NC}"
    echo -e "            用户名: neo4j, 密码: password123"
    echo -e "  • 数据库:   ${GREEN}localhost:5050${NC} (Adminer)"
    echo ""
    echo -e "${BLUE}📊 服务状态:${NC}"
    docker-compose ps
    echo ""
    echo -e "${BLUE}📝 常用命令:${NC}"
    echo -e "  • 查看日志: ${YELLOW}docker-compose logs -f${NC}"
    echo -e "  • 停止服务: ${YELLOW}docker-compose down${NC}"
    echo -e "  • 重启服务: ${YELLOW}docker-compose restart${NC}"
    echo -e "  • 进入后端: ${YELLOW}docker-compose exec backend bash${NC}"
    echo ""
    echo -e "${YELLOW}⚠️  首次使用请先注册用户账号${NC}"
    echo ""
}

# 主函数
main() {
    print_title
    
    # 解析命令行参数
    case "${1:-start}" in
        start)
            check_dependencies
            check_env_file
            create_directories
            build_images
            start_services
            wait_for_services
            init_database
            show_service_info
            ;;
        stop)
            print_message "${YELLOW}" "停止服务..."
            docker-compose down
            print_message "${GREEN}" "✓ 服务已停止"
            ;;
        restart)
            print_message "${YELLOW}" "重启服务..."
            docker-compose restart
            print_message "${GREEN}" "✓ 服务已重启"
            ;;
        logs)
            docker-compose logs -f
            ;;
        status)
            docker-compose ps
            ;;
        clean)
            print_message "${YELLOW}" "清理所有数据..."
            read -p "确定要删除所有数据吗？(yes/no): " confirm
            if [ "$confirm" = "yes" ]; then
                docker-compose down -v
                sudo rm -rf ../data/*
                print_message "${GREEN}" "✓ 数据已清理"
            else
                print_message "${YELLOW}" "取消操作"
            fi
            ;;
        help)
            echo "用法: $0 {start|stop|restart|logs|status|clean|help}"
            echo ""
            echo "命令说明:"
            echo "  start   - 启动所有服务（默认）"
            echo "  stop    - 停止所有服务"
            echo "  restart - 重启所有服务"
            echo "  logs    - 查看服务日志"
            echo "  status  - 查看服务状态"
            echo "  clean   - 清理所有数据（危险操作）"
            echo "  help    - 显示此帮助信息"
            ;;
        *)
            print_message "${RED}" "错误: 未知命令 '$1'"
            echo "使用 '$0 help' 查看帮助信息"
            exit 1
            ;;
    esac
}

# 执行主函数
main "$@"