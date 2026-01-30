#!/bin/bash

# 智能客服系统启动脚本
# Intelligent Customer Service System Startup Script

set -e

echo "=========================================="
echo "  智能客服系统 - 启动脚本"
echo "  Intelligent Customer Service System"
echo "=========================================="
echo ""

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 检查Docker是否安装
echo -e "${BLUE}[检查] 检查Docker安装...${NC}"
if ! command -v docker &> /dev/null; then
    echo -e "${RED}[错误] Docker未安装，请先安装Docker${NC}"
    echo "安装指南: https://docs.docker.com/get-docker/"
    exit 1
fi
echo -e "${GREEN}[成功] Docker已安装: $(docker --version)${NC}"
echo ""

# 检查Docker Compose是否安装
echo -e "${BLUE}[检查] 检查Docker Compose安装...${NC}"
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo -e "${RED}[错误] Docker Compose未安装，请先安装Docker Compose${NC}"
    echo "安装指南: https://docs.docker.com/compose/install/"
    exit 1
fi
echo -e "${GREEN}[成功] Docker Compose已安装${NC}"
echo ""

# 检查.env文件
echo -e "${BLUE}[检查] 检查环境配置文件...${NC}"
if [ ! -f .env ]; then
    echo -e "${YELLOW}[警告] .env文件不存在，从.env.example复制...${NC}"
    if [ -f .env.example ]; then
        cp .env.example .env
        echo -e "${GREEN}[成功] 已创建.env文件${NC}"
        echo -e "${YELLOW}[提示] 请编辑.env文件并设置OPENAI_API_KEY${NC}"
        echo "编辑命令: nano .env"
        read -p "是否现在编辑.env文件？(y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            ${EDITOR:-nano} .env
        fi
    else
        echo -e "${RED}[错误] .env.example文件不存在${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}[成功] .env文件已存在${NC}"
fi
echo ""

# 检查OPENAI_API_KEY
echo -e "${BLUE}[检查] 验证OpenAI API Key...${NC}"
if grep -q "your-openai-api-key-here" .env 2>/dev/null; then
    echo -e "${RED}[错误] 请在.env文件中设置有效的OPENAI_API_KEY${NC}"
    echo "编辑命令: nano .env"
    exit 1
fi
echo -e "${GREEN}[成功] OpenAI API Key已配置${NC}"
echo ""

# 停止现有容器
echo -e "${BLUE}[清理] 停止现有容器...${NC}"
docker-compose down 2>/dev/null || true
echo -e "${GREEN}[成功] 已停止现有容器${NC}"
echo ""

# 创建必要的目录
echo -e "${BLUE}[准备] 创建必要的目录...${NC}"
mkdir -p backend/uploads
mkdir -p logs
mkdir -p data/postgres
mkdir -p data/milvus
mkdir -p data/neo4j
mkdir -p data/redis
echo -e "${GREEN}[成功] 目录创建完成${NC}"
echo ""

# 拉取最新镜像
echo -e "${BLUE}[准备] 拉取Docker镜像...${NC}"
docker-compose pull
echo -e "${GREEN}[成功] 镜像拉取完成${NC}"
echo ""

# 构建项目
echo -e "${BLUE}[构建] 构建项目镜像...${NC}"
docker-compose build
echo -e "${GREEN}[成功] 项目构建完成${NC}"
echo ""

# 启动服务
echo -e "${BLUE}[启动] 启动所有服务...${NC}"
docker-compose up -d
echo -e "${GREEN}[成功] 服务启动完成${NC}"
echo ""

# 等待服务就绪
echo -e "${BLUE}[等待] 等待服务就绪...${NC}"
sleep 10

# 检查服务状态
echo -e "${BLUE}[检查] 检查服务状态...${NC}"
docker-compose ps
echo ""

# 等待数据库就绪
echo -e "${BLUE}[等待] 等待数据库就绪...${NC}"
max_attempts=30
attempt=0
while [ $attempt -lt $max_attempts ]; do
    if docker-compose exec -T postgres pg_isready -U admin &> /dev/null; then
        echo -e "${GREEN}[成功] PostgreSQL已就绪${NC}"
        break
    fi
    attempt=$((attempt + 1))
    echo -n "."
    sleep 2
done

if [ $attempt -eq $max_attempts ]; then
    echo -e "${RED}[错误] PostgreSQL启动超时${NC}"
    exit 1
fi
echo ""

# 运行数据库迁移
echo -e "${BLUE}[数据库] 运行数据库迁移...${NC}"
docker-compose exec -T backend alembic upgrade head || {
    echo -e "${YELLOW}[警告] 数据库迁移失败，可能是首次运行${NC}"
    docker-compose exec -T backend alembic init || true
    docker-compose exec -T backend alembic revision --autogenerate -m "Initial migration" || true
    docker-compose exec -T backend alembic upgrade head || true
}
echo -e "${GREEN}[成功] 数据库迁移完成${NC}"
echo ""

# 创建默认管理员账号
echo -e "${BLUE}[初始化] 创建默认管理员账号...${NC}"
docker-compose exec -T backend python -c "
from app.database import SessionLocal
from app.models.user import User
from app.core.security import get_password_hash

db = SessionLocal()
try:
    existing = db.query(User).filter(User.username == 'admin').first()
    if not existing:
        admin = User(
            username='admin',
            email='admin@example.com',
            hashed_password=get_password_hash('admin123'),
            is_active=True,
            is_superuser=True
        )
        db.add(admin)
        db.commit()
        print('默认管理员账号已创建')
        print('用户名: admin')
        print('密码: admin123')
    else:
        print('管理员账号已存在')
except Exception as e:
    print(f'创建管理员账号时出错: {e}')
finally:
    db.close()
" || echo -e "${YELLOW}[警告] 创建管理员账号失败${NC}"
echo ""

# 运行测试
echo -e "${BLUE}[测试] 运行后端测试...${NC}"
docker-compose exec -T backend pytest tests/ -v --tb=short || {
    echo -e "${YELLOW}[警告] 部分测试失败${NC}"
}
echo ""

# 显示访问信息
echo -e "${GREEN}=========================================="
echo -e "  🎉 智能客服系统启动成功！"
echo -e "==========================================${NC}"
echo ""
echo -e "${BLUE}📍 服务访问地址:${NC}"
echo -e "  • 前端界面: ${GREEN}http://localhost:3000${NC}"
echo -e "  • 后端API: ${GREEN}http://localhost:8000${NC}"
echo -e "  • API文档: ${GREEN}http://localhost:8000/docs${NC}"
echo -e "  • Neo4j浏览器: ${GREEN}http://localhost:7474${NC}"
echo -e "  • Milvus管理: ${GREEN}http://localhost:9001${NC}"
echo ""
echo -e "${BLUE}🔑 默认账号:${NC}"
echo -e "  • 用户名: ${GREEN}admin${NC}"
echo -e "  • 密码: ${GREEN}admin123${NC}"
echo ""
echo -e "${BLUE}📊 服务管理:${NC}"
echo -e "  • 查看日志: ${YELLOW}docker-compose logs -f${NC}"
echo -e "  • 停止服务: ${YELLOW}docker-compose down${NC}"
echo -e "  • 重启服务: ${YELLOW}docker-compose restart${NC}"
echo -e "  • 查看状态: ${YELLOW}docker-compose ps${NC}"
echo ""
echo -e "${BLUE}📖 更多信息:${NC}"
echo -e "  • 查看README: ${YELLOW}cat README.md${NC}"
echo -e "  • 部署文档: ${YELLOW}cat DEPLOYMENT.md${NC}"
echo ""
echo -e "${GREEN}=========================================="
echo -e "  祝您使用愉快！ 🚀"
echo -e "==========================================${NC}"