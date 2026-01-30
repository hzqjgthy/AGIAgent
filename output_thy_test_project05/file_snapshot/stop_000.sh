#!/bin/bash

# 智能客服系统停止脚本
echo "🛑 停止智能客服系统..."

# 停止所有容器
docker-compose down

echo ""
echo "✅ 所有服务已停止"
echo ""
echo "💡 提示："
echo "  - 重新启动: ./start.sh"
echo "  - 删除数据卷: docker-compose down -v"
echo "  - 查看日志: docker-compose logs"