#!/bin/bash

# 智能客服系统 - 后端启动脚本

echo "🚀 启动智能客服系统后端服务..."

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装，请先安装 Python 3.12+"
    exit 1
fi

# 进入后端目录
cd "$(dirname "$0")"

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo "📦 创建Python虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source venv/bin/activate

# 安装依赖
echo "📥 安装Python依赖..."
pip install --upgrade pip
pip install -r requirements.txt

# 创建必要的目录
mkdir -p logs uploads data

# 检查环境变量文件
if [ ! -f ".env" ]; then
    echo "⚠️  警告: .env 文件不存在，使用默认配置"
    cat <<EOF > .env
DATABASE_URL=postgresql://admin:secure_password_123@localhost:5432/customer_service
REDIS_URL=redis://localhost:6379/0
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=graphrag_password_123
MILVUS_HOST=localhost
MILVUS_PORT=19530
OPENAI_API_KEY=
SECRET_KEY=your-secret-key-change-this-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
EOF
fi

# 运行数据库迁移
echo "🗄️  初始化数据库..."
python -c "from app.database.database import engine, Base; Base.metadata.create_all(bind=engine)"

# 启动服务
echo "✅ 启动FastAPI服务..."
echo "📍 API文档地址: http://localhost:8000/docs"
echo "📍 API地址: http://localhost:8000/api"

uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload