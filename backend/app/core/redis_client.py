"""
Redis client configuration
"""
import redis.asyncio as redis
from app.config import settings
from loguru import logger


class RedisClient:
    """Redis client wrapper"""
    
    def __init__(self):
        self.client = None
    
    async def connect(self):
        """Connect to Redis"""
        try:
            self.client = await redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True
            )
            await self.client.ping()
            logger.info("✅ Redis connected")
        except Exception as e:
            logger.error(f"Redis connection failed: {e}")
            self.client = None
    
    async def ping(self):
        """Ping Redis"""
        if self.client:
            return await self.client.ping()
        return False


# Global instance
redis_client = RedisClient()
