import redis.asyncio as redis

from .config import settings

redis_client = redis.from_url(settings.redis_url, decode_responses=True)


def heartbeat_key(service_name: str) -> str:
    return f"heartbeat:{service_name}"


async def mark_alive(service_name: str) -> None:
    await redis_client.set(heartbeat_key(service_name), "1", ex=settings.heartbeat_ttl_seconds)


async def is_alive(service_name: str) -> bool:
    return await redis_client.exists(heartbeat_key(service_name)) == 1
