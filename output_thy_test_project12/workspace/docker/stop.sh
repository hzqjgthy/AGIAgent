#!/bin/bash

# ========================================
# 智能客服系统 - Docker 停止脚本
# ========================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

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
    echo -e "${BLUE}  智能客服系统 - 停止服务工具${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

# 主函数
main() {
    print_title
    
    # 解析命令行参数
    case "${1:-stop}" in
        stop)
            print_message "${YELLOW}" "停止所有服务..."
            docker-compose down
            print_message "${GREEN}" "✓ 所有服务已停止"
            ;;
        
        clean)
            print_message "${YELLOW}" "停止所有服务并清理容器..."
            docker-compose down --remove-orphans
            print_message "${GREEN}" "✓ 服务已停止，容器已清理"
            ;;
        
        clean-data)
            print_message "${RED}" "⚠️  警告: 此操作将删除所有数据！"
            read -p "确定要删除所有数据吗？输入 'yes' 确认: " confirm
            
            if [ "$confirm" = "yes" ]; then
                print_message "${YELLOW}" "停止服务并清理所有数据..."
                docker-compose down -v
                print_message "${YELLOW}" "删除数据卷..."
                sudo rm -rf ../data/postgres/*
                sudo rm -rf ../data/neo4j/*
                sudo rm -rf ../data/redis/*
                sudo rm -rf ../backend/chroma_db/*
                print_message "${YELLOW}" "删除上传文件..."
                sudo rm -rf ../backend/uploads/*
                print_message "${GREEN}" "✓ 所有数据已清理"
            else
                print_message "${YELLOW}" "✗ 操作已取消"
            fi
            ;;
        
        clean-all)
            print_message "${RED}" "⚠️  警告: 此操作将删除所有数据、容器和镜像！"
            read -p "确定要执行完全清理吗？输入 'yes' 确认: " confirm
            
            if [ "$confirm" = "yes" ]; then
                print_message "${YELLOW}" "执行完全清理..."
                docker-compose down -v --rmi all --remove-orphans
                print_message "${YELLOW}" "删除数据目录..."
                sudo rm -rf ../data/*
                sudo rm -rf ../backend/chroma_db
                sudo rm -rf ../backend/uploads
                print_message "${YELLOW}" "删除 Docker 镜像..."
                docker images | grep 'intelligent-cs' | awk '{print $3}' | xargs -r docker rmi -f
                print_message "${GREEN}" "✓ 完全清理完成"
                print_message "${YELLOW}" "如需重新部署，请运行 ./start.sh"
            else
                print_message "${YELLOW}" "✗ 操作已取消"
            fi
            ;;
        
        restart)
            print_message "${YELLOW}" "重启所有服务..."
            docker-compose restart
            print_message "${GREEN}" "✓ 服务已重启"
            
            echo ""
            print_message "${YELLOW}" "等待服务就绪..."
            sleep 5
            
            # 显示服务状态
            docker-compose ps
            ;;
        
        status)
            echo ""
            print_message "${BLUE}" "服务状态:"
            echo ""
            docker-compose ps
            echo ""
            
            print_message "${BLUE}" "容器资源使用:"
            echo ""
            docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}"
            ;;
        
        logs)
            if [ -n "$2" ]; then
                print_message "${YELLOW}" "查看 $2 服务日志..."
                docker-compose logs -f "$2"
            else
                print_message "${YELLOW}" "查看所有服务日志..."
                docker-compose logs -f
            fi
            ;;
        
        backup)
            BACKUP_DIR="../backups/$(date +%Y%m%d_%H%M%S)"
            mkdir -p "$BACKUP_DIR"
            
            print_message "${YELLOW}" "创建备份到: $BACKUP_DIR"
            
            # 备份数据库
            print_message "${YELLOW}" "备份 PostgreSQL..."
            docker-compose exec -T postgres pg_dump -U admin intelligent_cs > "$BACKUP_DIR/postgres_backup.sql"
            
            print_message "${YELLOW}" "备份 Neo4j..."
            docker-compose exec neo4j neo4j-admin database dump neo4j --to-path=/backups
            docker cp neo4j:/backups/neo4j-backup.dump "$BACKUP_DIR/"
            
            print_message "${YELLOW}" "备份上传文件..."
            docker cp backend:/app/uploads "$BACKUP_DIR/"
            
            # 压缩备份
            print_message "${YELLOW}" "压缩备份文件..."
            tar -czf "${BACKUP_DIR}.tar.gz" -C "$BACKUP_DIR" .
            rm -rf "$BACKUP_DIR"
            
            print_message "${GREEN}" "✓ 备份完成: ${BACKUP_DIR}.tar.gz"
            ;;
        
        help)
            echo "用法: $0 {stop|clean|clean-data|clean-all|restart|status|logs|backup|help}"
            echo ""
            echo "命令说明:"
            echo "  stop       - 停止所有服务（默认）"
            echo "  clean      - 停止服务并清理容器"
            echo "  clean-data - 停止服务并删除所有数据（危险）"
            echo "  clean-all  - 完全清理，包括镜像（最危险）"
            echo "  restart    - 重启所有服务"
            echo "  status     - 查看服务状态和资源使用"
            echo "  logs       - 查看服务日志（可选指定服务名）"
            echo "  backup     - 创建数据备份"
            echo "  help       - 显示此帮助信息"
            echo ""
            echo "示例:"
            echo "  $0              # 停止服务"
            echo "  $0 clean        # 清理容器"
            echo "  $0 logs backend # 查看后端日志"
            echo "  $0 status       # 查看服务状态"
            ;;
        
        *)
            print_message "${RED}" "错误: 未知命令 '$1'"
            echo "使用 '$0 help' 查看帮助信息"
            exit 1
            ;;
    esac
    
    echo ""
}

# 执行主函数
main "$@"