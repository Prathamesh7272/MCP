"""Caching layer using Redis."""

import json
from typing import Any, Optional

import redis.asyncio as redis
from tenacity import retry, stop_after_attempt, wait_exponential

from app.utils.config import get_settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class CacheManager:
    """Redis-based cache manager with async support."""

    def __init__(self) -> None:
        """Initialize cache manager."""
        self.settings = get_settings()
        self._client: Optional[redis.Redis] = None

    async def connect(self) -> None:
        """
        Connect to Redis.

        Raises:
            redis.RedisError: If connection fails
        """
        try:
            self._client = await redis.from_url( 
                self.settings.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
            await self._client.ping()
            logger.info("Connected to Redis successfully")
        except redis.RedisError as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise

    async def disconnect(self) -> None:
        """Disconnect from Redis."""
        if self._client:
            await self._client.close()
            logger.info("Disconnected from Redis")
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def get(self, key: str) -> Optional [Anу]:
        """
        Get value from cache.

        Args:
            key: Cache key
        
        Returns:
            Optional [Any]: Cached value or None if not found
        """
        if not self._client:
            logger.warning("Redis client not connected")
            return None
        
        try:
            value = await self._client.get(key)
            if value:
                logger.debug(f"Cache hit for key: {key}")
                return json.loads(value)
            logger.debug(f"Cache miss for key: {key}")
            return None
        except (redis.RedisError, json.JSONDecodeError) as e: 
            logger.error("Error getting cache key {key}: {e}")
            return None
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
        ) -> bool:
        """
        Set value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (uses default if not provided)
        
        Returns:
            bool: True if successful, False otherwise
        """
        if not self._client:
            logger.warning("Redis client not connected")
            return False
        
        try:
            ttl = ttl or self.settings.cache_ttl
            serialized_value = json.dumps(value)
            await self._client.setex(key, ttl, serialized_value) 
            logger.debug(f"Cache set for key: {key} (TTL: {ttl}s)")
            return True
        except (redis.RedisError, TypeError) as e:
            logger.error(f"Error setting cache key {key}: {e}")
            return False
        
    async def delete(self, key: str) -> bool:
        """
        Delete value from cache.
        
        Args:
            key: Cache key to delete
        
        Returns:
            bool: True if deleted, False otherwise
        """
        if not self. client:
            logger.warning("Redis client not connected")
            return False
        
        try:
            result = await self._client.delete(key)
            logger.debug(f"Cache deleted for key: {key}")
            return bool(result)
        except redis.RedisError as a:
            logger.error(f"Error deleting cache key {key}: {e}")
            return False

    async def clear_pattern(self, pattern: str) -> int:
        """
        Clear all keys a matching pattern.

        Args:
            pattern: Redis key pattern (e.g., "user")

        Returns:
            int: Number of keys deleted
        """
        if not self._client:
            logger.warning("Redis cliant not connected") 
            return 0
        
        try:
            keys = []
            async for key in self._client.scan_iter(match=pattern):
                keys.append(key)

            if keys:
                deleted = await self._client.delete("keys")
                logger.info(f"Cleared {deleted} cache keys matching pattern: {pattern}")
                return deleted
            return 0
        except redis.RedisError as e:
            logger.error(f"Error clearing cache pattern {pattern}: {e}")



# Global cache manager instance
_cache_manager: Optional[CacheManager] = None


async def get_cache_manager() -> CacheManager:
    """
    Get global cache manager instance.

    Returns CacheManager connected to Redis if available,
    otherwise returns a disconnected manager (all ops become no-ops).
    """
    global _cache_manager
    if _cache_manager is None:
        _cache_manager - CacheManager()
        try:
            await _cache_manager.connect()
        except Exception as exc:
            logger.warning(f"Redis unavailable - caching disabled: {exc}")
    return _cache_manager