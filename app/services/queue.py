import json

from redis.asyncio import Redis

from app.config import settings


def get_redis_client() -> Redis:
    """Create a Redis client from configured connection URL."""
    return Redis.from_url(settings.redis_url, decode_responses=True)


async def enqueue_task(task_id: int) -> None:
    """Push a task payload into the configured Redis queue."""
    client = get_redis_client()
    try:
        payload = json.dumps({"task_id": task_id})
        await client.rpush(settings.redis_task_queue, payload)
    finally:
        await client.aclose()


async def dequeue_task(timeout_seconds: int = 5) -> dict | None:
    """Pop one task payload from queue with optional blocking timeout."""
    client = get_redis_client()
    try:
        item = await client.blpop(settings.redis_task_queue, timeout=timeout_seconds)
        if not item:
            return None
        _, payload = item
        return json.loads(payload)
    finally:
        await client.aclose()
