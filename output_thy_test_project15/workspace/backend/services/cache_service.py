'''
Redis缓存服务
'''
import redis.asyncio as aioredis
import json
from typing import Optional, Any
from loguru import logger
from config import settings

class CacheService:
    '''Redis缓存服务类'''
    
    def __init__(self):
        self.redis_client: Optional[aioredis.Redis] = None
        
    async def initialize(self):
        '''初始化Redis连接'''
        try:
            self.redis_client = await aioredis.from_url(
                settings.REDIS_URL,
                encoding='utf-8',
                decode_responses=True
            )
            await self.redis_client.ping()
            logger.info('✅ Redis缓存服务连接成功')
        except Exception as e:
            logger.error(f'❌ Redis连接失败: {str(e)}')
            raise
            
    async def close(self):
        '''关闭Redis连接'''
        if self.redis_client:
            await self.redis_client.close()
            logger.info('Redis连接已关闭')
            
    async def set(self, key: str, value: Any, expire: int = 3600) -> bool:
        '''设置缓存'''
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            await self.redis_client.setex(key, expire, value)
            return True
        except Exception as e:
            logger.error(f'设置缓存失败: {str(e)}')
            return False
            
    async def get(self, key: str) -> Optional[Any]:
        '''获取缓存'''
        try:
            value = await self.redis_client.get(key)
            if value:
                try:
                    return json.loads(value)
                except:
                    return value
            return None
        except Exception as e:
            logger.error(f'获取缓存失败: {str(e)}')
            return None
            
    async def delete(self, key: str) -> bool:
        '''删除缓存'''
        try:
            await self.redis_client.delete(key)
            return True
        except Exception as e:
            logger.error(f'删除缓存失败: {str(e)}')
            return False
            
    async def exists(self, key: str) -> bool:
        '''检查键是否存在'''
        try:
            return await self.redis_client.exists(key) > 0
        except Exception as e:
            logger.error(f'检查缓存存在失败: {str(e)}')
            return False
            
    async def expire(self, key: str, seconds: int) -> bool:
        '''设置过期时间'''
        try:
            await self.redis_client.expire(key, seconds)
            return True
        except Exception as e:
            logger.error(f'设置过期时间失败: {str(e)}')
            return False
            
    async def keys(self, pattern: str = '*') -> list:
        '''获取匹配的键'''
        try:
            return await self.redis_client.keys(pattern)
        except Exception as e:
            logger.error(f'获取键列表失败: {str(e)}')
            return []
            
    async def flush_db(self) -> bool:
        '''清空当前数据库'''
        try:
            await self.redis_client.flushdb()
            logger.info('数据库已清空')
            return True
        except Exception as e:
            logger.error(f'清空数据库失败: {str(e)}')
            return False