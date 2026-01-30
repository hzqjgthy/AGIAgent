#!/bin/bash

# 智能客服系统 - 前端启动脚本

echo "🚀 启动智能客服系统前端服务..."

# 检查Node.js环境
if ! command -v node &> /dev/null; then
    echo "❌ Node.js 未安装，请先安装 Node.js 18+"
    exit 1
fi

# 进入前端目录
cd "$(dirname "$0")"

# 检查node_modules
if [ ! -d "node_modules" ]; then
    echo "📦 安装依赖..."
    npm install
fi

# 启动开发服务器
echo "✅ 启动Vite开发服务器..."
echo "📍 访问地址: http://localhost:3000"

npm run dev