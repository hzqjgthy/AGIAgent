from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from database import get_db
from loguru import logger

router = APIRouter()

@router.get('/')
async def health_check():
    '''健康检查端点'''
    return {
        'status': 'healthy',
        'service': '智能客服系统',
        'version': '1.0.0'
    }

@router.get('/db')
async def check_database(db: Session = Depends(get_db)):
    '''检查数据库连接'''
    try:
        # 执行简单查询测试连接
        db.execute('SELECT 1')
        return {
            'status': 'healthy',
            'database': 'connected'
        }
    except Exception as e:
        logger.error(f'数据库健康检查失败: {str(e)}')
        return {
            'status': 'unhealthy',
            'database': 'disconnected',
            'error': str(e)
        }