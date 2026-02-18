from redis import asyncio as redis
import os
import json

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

class RedisClient:
    def __init__(self):
        self.client = None
    
    async def connect(self):
        self.client = await redis.from_url(REDIS_URL, decode_responses=True)
        return self.client
    
    async def close(self):
        if self.client:
            await self.client.close()
    
    async def is_idempotent(self, key: str) -> bool:
        result = await self.client.get(f"idem:{key}")
        return result is not None
    
    async def mark_done(self, key: str, result: str, ttl: int = 86400):
        await self.client.setex(f"idem:{key}", ttl, result)

redis_client = RedisClient()

async def get_redis():
    return redis_client.client
