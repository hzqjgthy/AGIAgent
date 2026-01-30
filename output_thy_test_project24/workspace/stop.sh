#!/bin/bash

# 智能客服系统停止脚本

set -e

echo "🛑 停止智能客服系统..."
echo ""

# 停止所有服务
docker-compose -f docker/docker-compose.yml down

echo ""
echo "✅ 所有服务已停止"
echo ""
echo "💡 提示："
echo "   - 数据卷已保留，重启不会丢失数据"
echo "   - 如需完全删除数据，运行: docker-compose -f docker/docker-compose.yml down -v"
echo "   - 重新启动系统，运行: ./start.sh"