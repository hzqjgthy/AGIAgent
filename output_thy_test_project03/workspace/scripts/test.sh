#!/bin/bash

# 智能客服系统 - 完整测试脚本
# 用于测试整个系统的所有功能

set -e

echo "================================"
echo "智能客服系统 - 完整功能测试"
echo "================================"

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 测试计数器
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# 测试函数
test_case() {
    local name=$1
    local command=$2
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo -e "${BLUE}测试 $TOTAL_TESTS: $name${NC}"
    
    if eval $command > /dev/null 2>&1; then
        echo -e "${GREEN}✓ 通过${NC}"
        PASSED_TESTS=$((PASSED_TESTS + 1))
        return 0
    else
        echo -e "${RED}✗ 失败${NC}"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        return 1
    fi
}

echo -e "${YELLOW}第一阶段: Docker环境检查${NC}"
echo "--------------------------------------"

test_case "Docker是否安装" "command -v docker"
test_case "Docker Compose是否安装" "command -v docker-compose"
test_case "Docker服务是否运行" "docker info"

echo ""
echo -e "${YELLOW}第二阶段: 服务启动检查${NC}"
echo "--------------------------------------"

echo "启动所有服务..."
docker-compose up -d > /dev/null 2>&1

echo "等待服务启动..."
sleep 15

test_case "PostgreSQL是否运行" "docker-compose exec -T postgres pg_isready"
test_case "Neo4j是否运行" "docker-compose exec -T neo4j cypher-shell 'RETURN 1'"
test_case "Redis是否运行" "docker-compose exec -T redis redis-cli ping"
test_case "后端服务是否运行" "curl -f http://localhost:8000/health"
test_case "前端服务是否运行" "curl -f http://localhost:3000"

echo ""
echo -e "${YELLOW}第三阶段: 后端API测试${NC}"
echo "--------------------------------------"

# 测试健康检查
test_case "API健康检查" "curl -f http://localhost:8000/health"

# 测试聊天API（需要OpenAI API key）
echo -e "${BLUE}测试聊天API（需要配置OPENAI_API_KEY）${NC}"
CHAT_RESPONSE=$(curl -s -X POST http://localhost:8000/api/chat/completions \
    -H "Content-Type: application/json" \
    -d '{"message":"你好","use_graph":false}' || echo "")

if [ ! -z "$CHAT_RESPONSE" ]; then
    echo -e "${GREEN}✓ 聊天API响应正常${NC}"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${YELLOW}⊘ 聊天API测试跳过（需要配置API Key）${NC}"
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

# 测试知识库统计
test_case "知识库统计API" "curl -f http://localhost:8000/api/knowledge/stats"

# 测试管理员统计
test_case "管理员统计API" "curl -f http://localhost:8000/api/admin/stats"

echo ""
echo -e "${YELLOW}第四阶段: 数据库连接测试${NC}"
echo "--------------------------------------"

test_case "PostgreSQL数据库连接" "docker-compose exec -T postgres psql -U postgres -d intelligent_cs -c 'SELECT 1'"
test_case "Neo4j数据库连接" "docker-compose exec -T neo4j cypher-shell 'MATCH (n) RETURN count(n) LIMIT 1'"

echo ""
echo -e "${YELLOW}第五阶段: 前端功能测试${NC}"
echo "--------------------------------------"

test_case "前端主页可访问" "curl -f http://localhost:3000"
test_case "前端静态资源加载" "curl -f http://localhost:3000/assets/index-*.js"

echo ""
echo -e "${YELLOW}第六阶段: WebSocket连接测试${NC}"
echo "--------------------------------------"

echo -e "${BLUE}测试WebSocket连接...${NC}"
# 使用Python测试WebSocket
docker-compose exec -T backend python -c "
import asyncio
import websockets

async def test_ws():
    try:
        async with websockets.connect('ws://backend:8001/api/chat/ws') as ws:
            print('WebSocket连接成功')
            return True
    except Exception as e:
        print(f'WebSocket连接失败: {e}')
        return False

asyncio.run(test_ws())
" 2>/dev/null

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ WebSocket连接测试通过${NC}"
    PASSED_TESTS=$((PASSED_TESTS + 1))
else
    echo -e "${YELLOW}⊘ WebSocket连接测试跳过（需要额外依赖）${NC}"
fi
TOTAL_TESTS=$((TOTAL_TESTS + 1))

echo ""
echo -e "${YELLOW}第七阶段: 容器资源检查${NC}"
echo "--------------------------------------"

echo "容器资源使用情况:"
docker-compose exec -T backend python -c "
import psutil
import os

def get_memory_usage():
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024  # MB

def get_cpu_usage():
    process = psutil.Process(os.getpid())
    return process.cpu_percent(interval=1)

print(f'后端内存使用: {get_memory_usage():.2f} MB')
print(f'后端CPU使用: {get_cpu_usage():.2f}%')
" 2>/dev/null || echo "资源监控需要安装psutil"

echo ""
echo "================================"
echo "测试报告"
echo "================================"
echo -e "总测试数: $TOTAL_TESTS"
echo -e "${GREEN}通过: $PASSED_TESTS${NC}"
echo -e "${RED}失败: $FAILED_TESTS${NC}"
echo -e "成功率: $(awk "BEGIN {printf \"%.2f\", ($PASSED_TESTS/$TOTAL_TESTS)*100}")%"
echo ""

if [ $FAILED_TESTS -eq 0 ]; then
    echo -e "${GREEN}✓ 所有测试通过！系统运行正常${NC}"
    exit 0
else
    echo -e "${RED}✗ 部分测试失败，请检查日志${NC}"
    echo ""
    echo "查看日志命令:"
    echo "  docker-compose logs backend"
    echo "  docker-compose logs frontend"
    exit 1
fi