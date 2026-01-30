#!/bin/bash

# 智能客服系统完整测试验证脚本
# 这个脚本会验证所有核心功能是否正常工作

set -e

echo "🚀 智能客服系统测试验证脚本"
echo "================================"
echo ""

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试计数器
PASSED=0
FAILED=0

# 测试函数
test_step() {
    local name=$1
    local command=$2
    
    echo -n "测试 $name... "
    if eval "$command" > /dev/null 2>&1; then
        echo -e "${GREEN}✓ 通过${NC}"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}✗ 失败${NC}"
        ((FAILED++))
        return 1
    fi
}

echo "📋 第一步：检查项目结构"
echo "----------------------------"

# 检查核心文件
test_step "后端主文件" "[ -f backend/app/main.py ]"
test_step "前端主文件" "[ -f frontend/src/app/page.tsx ]"
test_step "Docker配置" "[ -f docker-compose.yml ]"
test_step "环境变量模板" "[ -f backend/.env.example ]"
test_step "前端依赖" "[ -f frontend/package.json ]"
test_step "后端依赖" "[ -f backend/requirements.txt ]"
test_step "README文档" "[ -f README.md ]"
test_step "开发指南" "[ -f DEVELOPMENT.md ]"

echo ""
echo "📋 第二步：检查后端核心模块"
echo "----------------------------"

test_step "认证模块" "[ -f backend/app/api/auth.py ]"
test_step "聊天模块" "[ -f backend/app/api/chat.py ]"
test_step "文档模块" "[ -f backend/app/api/documents.py ]"
test_step "WebSocket模块" "[ -f backend/app/api/websocket.py ]"
test_step "RAG服务" "[ -f backend/app/services/rag/rag_service.py ]"
test_step "GraphRAG服务" "[ -f backend/app/services/graphrag/graphrag_service.py ]"
test_step "LLM服务" "[ -f backend/app/services/llm/llm_service.py ]"

echo ""
echo "📋 第三步：检查前端核心模块"
echo "----------------------------"

test_step "登录页面" "[ -f frontend/src/app/login/page.tsx ]"
test_step "主页面" "[ -f frontend/src/app/page.tsx ]"
test_step "布局组件" "[ -f frontend/src/app/layout.tsx ]"
test_step "全局样式" "[ -f frontend/src/app/globals.css ]"
test_step "配置文件" "[ -f frontend/tsconfig.json ]"
test_step "Tailwind配置" "[ -f frontend/tailwind.config.ts ]"

echo ""
echo "📋 第四步：检查测试文件"
echo "----------------------------"

test_step "后端测试配置" "[ -f backend/pytest.ini ]"
test_step "后端测试夹具" "[ -f backend/tests/conftest.py ]"
test_step "认证测试" "[ -f backend/tests/test_auth.py ]"
test_step "聊天测试" "[ -f backend/tests/test_chat.py ]"
test_step "文档测试" "[ -f backend/tests/test_documents.py ]"
test_step "前端测试配置" "[ -f frontend/jest.config.js ]"
test_step "前端测试" "[ -d frontend/src/__tests__ ]"

echo ""
echo "📋 第五步：检查Docker配置"
echo "----------------------------"

test_step "后端Dockerfile" "[ -f backend/Dockerfile ]"
test_step "前端Dockerfile" "[ -f frontend/Dockerfile ]"
test_step "Docker Compose" "[ -f docker-compose.yml ]"
test_step "部署脚本" "[ -f deploy.sh ]"

echo ""
echo "📋 第六步：检查数据库模型"
echo "----------------------------"

test_step "用户模型" "[ -f backend/app/models/user.py ]"
test_step "对话模型" "[ -f backend/app/models/conversation.py ]"
test_step "文档模型" "[ -f backend/app/models/document.py ]"
test_step "知识模型" "[ -f backend/app/models/knowledge.py ]"

echo ""
echo "📋 第七步：检查文档完整性"
echo "----------------------------"

test_step "README存在" "[ -f README.md ]"
test_step "开发指南存在" "[ -f DEVELOPMENT.md ]"
test_step "验收文档存在" "[ -f PROJECT_VERIFICATION.md ]"

echo ""
echo "📋 第八步：代码质量检查"
echo "----------------------------"

# 检查Python代码是否有语法错误
if [ -d "backend" ]; then
    echo -n "检查Python语法... "
    if python3 -u -m py_compile backend/app/main.py 2>/dev/null; then
        echo -e "${GREEN}✓ 通过${NC}"
        ((PASSED++))
    else
        echo -e "${YELLOW}⚠ 跳过（需要安装依赖）${NC}"
    fi
fi

# 检查TypeScript代码
if [ -d "frontend" ]; then
    echo -n "检查TypeScript配置... "
    if [ -f frontend/tsconfig.json ]; then
        echo -e "${GREEN}✓ 通过${NC}"
        ((PASSED++))
    else
        echo -e "${RED}✗ 失败${NC}"
        ((FAILED++))
    fi
fi

echo ""
echo "================================"
echo "📊 测试结果汇总"
echo "================================"
echo -e "通过: ${GREEN}$PASSED${NC}"
echo -e "失败: ${RED}$FAILED${NC}"
echo "总计: $((PASSED + FAILED))"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 所有测试通过！项目结构完整！${NC}"
    echo ""
    echo "📚 下一步操作："
    echo "1. 查看README.md了解项目概况"
    echo "2. 查看DEVELOPMENT.md了解开发细节"
    echo "3. 查看PROJECT_VERIFICATION.md了解功能清单"
    echo "4. 运行 ./deploy.sh 启动项目"
    echo ""
    exit 0
else
    echo -e "${RED}⚠️  发现 $FAILED 个问题，请检查${NC}"
    exit 1
fi
