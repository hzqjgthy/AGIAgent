#!/bin/bash

# 智能客服系统停止脚本

set -e

echo "🛑 智能客服系统 - 停止脚本"
echo "================================"

# 停止所有服务
echo "⏹️  停止所有服务..."
docker-compose down

echo ""
echo "✅ 所有服务已停止"
echo ""
echo "💡 提示:"
echo "   - 重新启动: ./start.sh"
echo "   - 删除所有数据: docker-compose down -v"
echo ""
