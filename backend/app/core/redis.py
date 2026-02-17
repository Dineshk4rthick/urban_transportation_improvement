"""
Redis connection manager for event streaming and caching.
Falls back to fakeredis when a real Redis server is unavailable.
"""
import redis.asyncio as aioredis
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)

_redis_pool: aioredis.Redis | None = None
_using_fakeredis: bool = False


async def get_redis() -> aioredis.Redis:
    """Get or create the Redis connection pool.
    Falls back to fakeredis automatically if the real server is unreachable."""
    global _redis_pool, _using_fakeredis
    if _redis_pool is None:
        try:
            pool = aioredis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                max_connections=50,
            )
            await pool.ping()
            _redis_pool = pool
            _using_fakeredis = False
            logger.info("redis_connected", url=settings.REDIS_URL)
        except Exception:
            import fakeredis.aioredis as fakeasync
            _redis_pool = fakeasync.FakeRedis(decode_responses=True)
            _using_fakeredis = True
            logger.warning("redis_fallback_to_fakeredis",
                           reason="Real Redis unavailable, using in-memory fake")
    return _redis_pool


async def close_redis():
    """Close the Redis connection pool."""
    global _redis_pool, _using_fakeredis
    if _redis_pool and not _using_fakeredis:
        await _redis_pool.close()
    _redis_pool = None
    _using_fakeredis = False
