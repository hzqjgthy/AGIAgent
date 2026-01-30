#!/bin/bash

echo '🛑 智能客服系统 - 停止脚本'
echo '================================'

# 停止所有服务
echo '⏹️  停止Docker容器...'
docker-compose down

echo ''
echo '✅ 所有服务已停止'
echo ''
echo '📝 如需删除数据卷，请运行:'
echo '   docker-compose down -v'
echo ''
echo '📝 如需重新启动，请运行:'
echo '   ./start.sh'