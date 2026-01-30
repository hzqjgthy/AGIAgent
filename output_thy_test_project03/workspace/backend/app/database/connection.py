"""
数据库连接配置
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from typing import Generator
import logging

from app.core.config import settings
from app.models.database import Base

logger = logging.getLogger(__name__)

# 创建数据库引擎
engine = create_engine(
    settings.DATABASE_URL,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
    echo=settings.DEBUG,
)

# 创建SessionLocal类
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """初始化数据库，创建所有表"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info('✅ 数据库表创建成功')
    except Exception as e:
        logger.error(f'❌ 数据库初始化失败: {str(e)}')
        raise

def get_db() -> Generator[Session, None, None]:
    """
    获取数据库会话
    用于FastAPI依赖注入
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class DatabaseManager:
    """数据库管理器"""
    
    def __init__(self):
        self.engine = engine
        self.session_factory = SessionLocal
    
    def create_session(self) -> Session:
        """创建新的数据库会话"""
        return self.session_factory()
    
    def init_database(self):
        """初始化数据库"""
        init_db()
    
    def drop_all_tables(self):
        """删除所有表（慎用）"""
        Base.metadata.drop_all(bind=engine)
        logger.warning('⚠️  所有数据库表已删除')
    
    def recreate_tables(self):
        """重新创建所有表"""
        self.drop_all_tables()
        self.init_db()
        logger.info('🔄 数据库表已重新创建')

# 全局数据库管理器实例
db_manager = DatabaseManager()