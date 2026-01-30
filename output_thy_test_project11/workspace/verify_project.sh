#!/bin/bash

# 智能客服系统 - 项目验证脚本

echo "🔍 智能客服系统 - 项目结构验证"
echo "================================"
echo ""

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查函数
check_file() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}✓${NC} $1"
        return 0
    else
        echo -e "${RED}✗${NC} $1 (缺失)"
        return 1
    fi
}

check_dir() {
    if [ -d "$1" ]; then
        echo -e "${GREEN}✓${NC} $1/"
        return 0
    else
        echo -e "${RED}✗${NC} $1/ (缺失)"
        return 1
    fi
}

# 计数器
total=0
passed=0

# 检查核心配置文件
echo "📋 核心配置文件:"
check_file ".env.example" && ((passed++)) || ((total++))
check_file ".gitignore" && ((passed++)) || ((total++))
check_file "README.md" && ((passed++)) || ((total++))
check_file "docker-compose.yml" && ((passed++)) || ((total++))
check_file "start.sh" && ((passed++)) || ((total++))
check_file "stop.sh" && ((passed++)) || ((total++))
echo ""

# 检查后端结构
echo "🐍 后端结构 (Python/FastAPI):"
check_dir "backend" && ((passed++)) || ((total++))
check_file "backend/Dockerfile" && ((passed++)) || ((total++))
check_file "backend/requirements.txt" && ((passed++)) || ((total++))
check_dir "backend/app" && ((passed++)) || ((total++))
check_file "backend/app/main.py" && ((passed++)) || ((total++))
check_dir "backend/app/api" && ((passed++)) || ((total++))
check_dir "backend/app/core" && ((passed++)) || ((total++))
check_dir "backend/app/models" && ((passed++)) || ((total++))
check_dir "backend/app/services" && ((passed++)) || ((total++))
check_dir "backend/app/services/rag" && ((passed++)) || ((total++))
check_dir "backend/app/services/graph" && ((passed++)) || ((total++))
check_file "backend/app/services/rag/rag_service.py" && ((passed++)) || ((total++))
check_file "backend/app/services/graph/graphrag_service.py" && ((passed++)) || ((total++))
echo ""

# 检查前端结构
echo "⚛️  前端结构 (React/TypeScript):"
check_dir "frontend" && ((passed++)) || ((total++))
check_file "frontend/Dockerfile" && ((passed++)) || ((total++))
check_file "frontend/nginx.conf" && ((passed++)) || ((total++))
check_file "frontend/package.json" && ((passed++)) || ((total++))
check_file "frontend/vite.config.ts" && ((passed++)) || ((total++))
check_file "frontend/tsconfig.json" && ((passed++)) || ((total++))
check_file "frontend/tsconfig.node.json" && ((passed++)) || ((total++))
check_file "frontend/tailwind.config.js" && ((passed++)) || ((total++))
check_file "frontend/postcss.config.js" && ((passed++)) || ((total++))
check_dir "frontend/src" && ((passed++)) || ((total++))
check_file "frontend/src/main.tsx" && ((passed++)) || ((total++))
check_file "frontend/src/index.css" && ((passed++)) || ((total++))
check_file "frontend/index.html" && ((passed++)) || ((total++))
check_dir "frontend/src/pages" && ((passed++)) || ((total++))
check_dir "frontend/src/components" && ((passed++)) || ((total++))
check_dir "frontend/src/services" && ((passed++)) || ((total++))
check_dir "frontend/src/store" && ((passed++)) || ((total++))
echo ""

# 检查测试文件
echo "🧪 测试文件:"
check_dir "backend/tests" && ((passed++)) || ((total++))
check_file "backend/tests/test_rag.py" && ((passed++)) || ((total++))
check_file "backend/tests/test_graphrag.py" && ((passed++)) || ((total++))
check_file "backend/tests/test_api.py" && ((passed++)) || ((total++))
echo ""

# 统计结果
total=$((total + passed))
echo "================================"
echo "📊 验证结果: $passed / $total 项通过"
echo ""

if [ $passed -eq $total ]; then
    echo -e "${GREEN}🎉 项目结构完整！所有文件都已创建。${NC}"
    echo ""
    echo "📦 下一步操作："
    echo "   1. 配置环境变量: cp .env.example .env"
    echo "   2. 编辑 .env 文件，设置 OPENAI_API_KEY 等必要配置"
    echo "   3. 启动项目: ./start.sh"
    echo ""
    exit 0
else
    echo -e "${YELLOW}⚠️  项目结构不完整，请检查缺失的文件。${NC}"
    echo ""
    exit 1
fi
