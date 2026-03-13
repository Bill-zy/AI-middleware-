"""Cache layer for AI Middleware using Redis."""

import hashlib
import json
from typing import Any

from ai_middleware.config.settings import get_settings

settings = get_settings()


def generate_request_key(
    provider: str,
    model: str,
    prompt: str,
    messages: list[dict[str, str]] | None = None,
    **kwargs: Any,
) -> str:
    """Generate a cache key from request parameters.

    Args:
        provider: Provider name (openai, anthropic, local)
        model: Model identifier
        prompt: Text prompt
        messages: Optional chat messages
        **kwargs: Additional parameters

    Returns:
        Cache key string
    """
    # Create a deterministic request fingerprint
    request_data = {
        "provider": provider,
        "model": model,
        "prompt": prompt,
    }

    if messages:
        request_data["messages"] = messages

    # Add any additional parameters that affect response
    for key in ["temperature", "max_tokens", "top_p"]:
        if key in kwargs:
            request_data[key] = kwargs[key]

    # Sort keys for consistent hashing
    fingerprint = json.dumps(request_data, sort_keys=True)
    hash_value = hashlib.sha256(fingerprint.encode()).hexdigest()[:16]

    return f"ai_middleware:cache:{provider}:{model}:{hash_value}"


class CacheManager:
    """Cache manager using in-memory dict (fallback) or Redis."""

    def __init__(self, redis_url: str | None = None):
        """Initialize cache manager.

        Args:
            redis_url: Optional Redis connection URL
        """
        self.ttl = getattr(settings, "cache_ttl_seconds", 300)
        self._memory_cache: dict[str, tuple[Any, float]] = {}
        self._redis_url = redis_url or getattr(settings, "redis_url", None)
        self._redis = None

        # Try to connect to Redis if available
        if self._redis_url:
            try:
                import aioredis
                self._redis = aioredis.from_url(self._redis_url)
            except Exception:
                # Fall back to in-memory cache
                self._redis = None

    def generate_key(
        self,
        provider: str,
        model: str,
        prompt: str,
        messages: list[dict[str, str]] | None = None,
        **kwargs: Any,
    ) -> str:
        """Generate cache key for request.

        Args:
            provider: Provider name
            model: Model identifier
            prompt: Text prompt
            messages: Optional chat messages
            **kwargs: Additional parameters

        Returns:
            Cache key string
        """
        return generate_request_key(provider, model, prompt, messages, **kwargs)

    async def get(self, key: str) -> Any | None:
        """Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found
        """
        # Try Redis first
        if self._redis:
            try:
                value = await self._redis.get(key)
                if value:
                    return json.loads(value)
            except Exception:
                pass

        # Fall back to memory cache
        if key in self._memory_cache:
            value, expiry = self._memory_cache[key]
            if expiry > 0 and expiry < __import__("time").time():
                del self._memory_cache[key]
                return None
            return value

        return None

    async def set(self, key: str, value: Any, ttl: int | None = None) -> bool:
        """Set value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (uses default if None)

        Returns:
            True if successful
        """
        ttl = ttl or self.ttl

        # Try Redis first
        if self._redis:
            try:
                await self._redis.set(
                    key,
                    json.dumps(value),
                    ex=ttl,
                )
                return True
            except Exception:
                pass

        # Fall back to memory cache
        import time
        expiry = time.time() + ttl if ttl > 0 else 0
        self._memory_cache[key] = (value, expiry)
        return True

    async def delete(self, key: str) -> bool:
        """Delete value from cache.

        Args:
            key: Cache key

        Returns:
            True if deleted
        """
        # Try Redis first
        if self._redis:
            try:
                await self._redis.delete(key)
            except Exception:
                pass

        # Also delete from memory cache
        if key in self._memory_cache:
            del self._memory_cache[key]

        return True

    async def clear(self) -> bool:
        """Clear all cache entries.

        Returns:
            True if successful
        """
        if self._redis:
            try:
                await self._redis.flushdb()
            except Exception:
                pass

        self._memory_cache.clear()
        return True