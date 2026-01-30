import pytest
import asyncio
from typing import AsyncGenerator, Generator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker

from main import app
from app.core.database import Base, get_db
from app.core.config import settings

# 测试数据库URL
TEST_DATABASE_URL = 'sqlite+aiosqlite:///:memory:'

# 创建测试引擎
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    connect_args={'check_same_thread': False}
)

# 创建测试会话
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False
)

@pytest.fixture(scope='session')
def event_loop() -> Generator:
    """创建事件循环"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope='function')
async def db_session() -> AsyncGenerator:
    """创建测试数据库会话"""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with TestSessionLocal() as session:
        yield session
    
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture(scope='function')
async def client(db_session: AsyncSession) -> AsyncGenerator:
    """创建测试客户端"""
    def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as ac:
        yield ac
    
    app.dependency_overrides.clear()

@pytest.fixture
def mock_user_token():
    """模拟用户令牌"""
    return 'test_token_123456'

@pytest.fixture
def sample_document():
    """示例文档数据"""
    return {
        'title': '测试文档',
        'description': '这是一个测试文档',
        'category': '测试',
        'filename': 'test.txt',
        'file_size': 1024
    }

@pytest.fixture
def sample_conversation():
    """示例对话数据"""
    return {
        'title': '测试对话',
        'status': 'active'
    }

@pytest.fixture
def sample_message():
    """示例消息数据"""
    return {
        'role': 'user',
        'content': '你好，有什么可以帮助您的吗？'
    }