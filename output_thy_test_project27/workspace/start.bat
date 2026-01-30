@echo off
chcp 65001 >nul
echo ==========================================
echo    智能客服系统 - 启动脚本 (Windows)
echo ==========================================
echo.

echo 检查Docker环境...
docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: Docker未安装，请先安装Docker Desktop
    pause
    exit /b 1
)

docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: Docker Compose未安装，请先安装Docker Compose
    pause
    exit /b 1
)

echo ✓ Docker环境检查通过
echo.

echo 创建数据目录...
if not exist "data\chroma" mkdir data\chroma
if not exist "data\graph" mkdir data\graph
if not exist "knowledge_base" mkdir knowledge_base
echo ✓ 目录创建完成
echo.

echo 启动Docker容器...
docker-compose up -d --build
if errorlevel 1 (
    echo ❌ 启动失败
    pause
    exit /b 1
)

echo.
echo 等待服务启动...
timeout /t 5 /nobreak >nul

echo.
echo 检查服务状态...
docker-compose ps

echo.
echo 初始化知识库数据...
docker-compose exec -T backend python init_data.py

echo.
echo ==========================================
echo    ✓ 系统启动成功！
echo ==========================================
echo.
echo 访问地址：
echo   前端界面: http://localhost
echo   后端API:  http://localhost:8000
echo   API文档:  http://localhost:8000/docs
echo.
echo 停止服务: docker-compose down
echo 查看日志: docker-compose logs -f
echo ==========================================
echo.
pause