#!/bin/bash

# 项目完整性检查脚本

echo "🔍 检查智能客服系统项目完整性..."
echo ""

ERRORS=0

# 检查必需的文件
echo "📁 检查必需的文件..."

files=(
    "docker-compose.yml"
    "docker-compose.prod.yml"
    ".env.example"
    "README.md"
    "backend/requirements.txt"
    "backend/Dockerfile"
    "backend/app/main.py"
    "backend/app/core/config.py"
    "backend/app/api/chat.py"
    "backend/app/api/documents.py"
    "backend/app/models/database.py"
    "backend/app/services/rag/retriever.py"
    "backend/app/services/graphrag/graph_builder.py"
    "backend/app/services/llm/chat_engine.py"
    "frontend/Dockerfile"
    "frontend/package.json"
    "nginx/nginx.conf"
    "scripts/deploy.sh"
)

for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✅ $file"
    else
        echo "  ❌ $file - 缺失"
        ERRORS=$((ERRORS + 1))
    fi
done

echo ""
echo "🔧 检查目录结构..."

dirs=(
    "backend/app"
    "backend/app/api"
    "backend/app/core"
    "backend/app/models"
    "backend/app/services/rag"
    "backend/app/services/graphrag"
    "backend/app/services/llm"
    "backend/tests"
    "frontend/src"
    "frontend/src/components"
    "frontend/src/pages"
    "frontend/src/services"
    "nginx"
    "scripts"
)

for dir in "${dirs[@]}"; do
    if [ -d "$dir" ]; then
        echo "  ✅ $dir/"
    else
        echo "  ❌ $dir/ - 缺失"
        ERRORS=$((ERRORS + 1))
    fi
done

echo ""
echo "📊 检查统计..."

# 统计Python文件数量
py_files=$(find backend -name "*.py" -type f 2>/dev/null | wc -l)
echo "  Python文件: $py_files"

# 统计TypeScript/React文件数量
tsx_files=$(find frontend/src -name "*.tsx" -o -name "*.ts" 2>/dev/null | wc -l)
echo "  TypeScript/React文件: $tsx_files"

# 统计测试文件数量
test_files=$(find backend/tests frontend/src/tests -name "*.py" -o -name "*.tsx" 2>/dev/null | wc -l)
echo "  测试文件: $test_files"

echo ""
if [ $ERRORS -eq 0 ]; then
    echo "✅ 项目完整性检查通过！"
    echo ""
    echo "📝 下一步操作："
    echo "1. 复制环境变量: cp .env.example .env"
    echo "2. 编辑.env文件，填入OpenAI API密钥"
    echo "3. 运行部署脚本: ./scripts/deploy.sh"
    echo ""
    exit 0
else
    echo "❌ 发现 $ERRORS 个问题，请修复后再部署"
    echo ""
    exit 1
fi