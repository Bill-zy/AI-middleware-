"""Rate limiting middleware for AI Middleware."""

import time
from dataclasses import dataclass
from typing import Any

from ai_middleware.config.settings import get_settings

settings = get_settings()


@dataclass
class RateLimitConfig:
    """Rate limit configuration."""

    requests_per_minute: int = 60
    burst_size: int = 10


class TokenBucket:
    """Token bucket algorithm for rate limiting."""

    def __init__(self, capacity: int, refill_rate: float):
        """Initialize token bucket.

        Args:
            capacity: Maximum number of tokens
            refill_rate: Tokens added per second
        """
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = float(capacity)
        self._last_refill = time.time()

    def consume(self, tokens: int = 1) -> bool:
        """Try to consume tokens.

        Args:
            tokens: Number of tokens to consume

        Returns:
            True if tokens were consumed, False otherwise
        """
        self._refill()

        if self.tokens >= tokens:
            self.tokens -= tokens
            return True

        return False

    def _refill(self) -> None:
        """Refill tokens based on elapsed time."""
        now = time.time()
        elapsed = now - self._last_refill

        # Add tokens based on elapsed time
        new_tokens = elapsed * self.refill_rate
        self.tokens = min(self.capacity, self.tokens + new_tokens)
        self._last_refill = now


class RateLimitMiddleware:
    """Middleware for rate limiting API requests."""

    def __init__(
        self,
        app,
        exempt_paths: list[str] | None = None,
        rate_limit: int | None = None,
        use_redis: bool = False,
    ):
        """Initialize rate limit middleware.

        Args:
            app: The ASGI application
            exempt_paths: List of paths to skip rate limiting
            rate_limit: Requests per minute (uses settings if None)
            use_redis: Use Redis for distributed rate limiting
        """
        self.app = app
        self.exempt_paths = exempt_paths or [
            "/health",
            "/metrics",
            "/docs",
            "/openapi.json",
            "/redoc",
            "/",
        ]

        config = RateLimitConfig()
        self.requests_per_minute = rate_limit or getattr(
            settings, "rate_limit_per_minute", config.requests_per_minute
        )
        self.burst_size = config.burst_size
        self.refill_rate = self.requests_per_minute / 60.0

        self.use_redis = use_redis
        self._buckets: dict[str, TokenBucket] = {}

    def _get_bucket(self, key: str) -> TokenBucket:
        """Get or create token bucket for key.

        Args:
            key: Identifier for the bucket (e.g., API key)

        Returns:
            TokenBucket instance
        """
        if key not in self._buckets:
            self._buckets[key] = TokenBucket(
                capacity=self.burst_size,
                refill_rate=self.refill_rate,
            )
        return self._buckets[key]

    def _extract_key(self, scope: dict) -> str:
        """Extract rate limit key from request scope.

        Args:
            scope: The ASGI scope

        Returns:
            Key for rate limiting
        """
        # Use API key from scope state if available
        state = scope.get("state", {})
        api_key = state.get("api_key", "")
        if api_key:
            return f"api_key:{api_key}"

        # Fallback to IP address
        headers = dict(scope.get("headers", []))
        ip = headers.get(b"x-forwarded-for", b"").decode("utf-8", errors="ignore")
        if not ip:
            ip = headers.get(b"x-real-ip", b"unknown").decode("utf-8", errors="ignore")

        return f"ip:{ip}"

    async def __call__(self, scope, receive, send):
        """Process request with rate limiting.

        Args:
            scope: The ASGI scope
            receive: The ASGI receive
            send: The ASGI send
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"]

        # Skip exempt paths
        if any(path.startswith(exempt) for exempt in self.exempt_paths):
            await self.app(scope, receive, send)
            return

        # Check rate limit
        key = self._extract_key(scope)
        bucket = self._get_bucket(key)

        if not bucket.consume(1):
            # Rate limit exceeded - return 429
            await self._send_429(send)
            return

        await self.app(scope, receive, send)

    async def _send_429(self, send) -> None:
        """Send 429 Too Many Requests response."""
        await send({
            "type": "http.response.start",
            "status": 429,
            "headers": [
                (b"content-type", b"application/json"),
                (b"retry-after", b"60"),
            ],
        })
        await send({
            "type": "http.response.body",
            "body": b'{"detail": "Rate limit exceeded. Please try again later."}',
        })


class SlidingWindowRateLimiter:
    """Sliding window rate limiter with more accurate tracking."""

    def __init__(self, max_requests: int, window_seconds: int = 60):
        """Initialize sliding window rate limiter.

        Args:
            max_requests: Maximum requests allowed in window
            window_seconds: Time window in seconds
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = {}

    def is_allowed(self, key: str) -> bool:
        """Check if request is allowed.

        Args:
            key: Identifier for the client

        Returns:
            True if allowed, False if over limit
        """
        now = time.time()

        if key not in self._requests:
            self._requests[key] = []

        # Remove old requests outside the window
        self._requests[key] = [
            t for t in self._requests[key]
            if now - t < self.window_seconds
        ]

        # Check if limit exceeded
        if len(self._requests[key]) >= self.max_requests:
            return False

        # Add current request
        self._requests[key].append(now)
        return True

    def get_remaining(self, key: str) -> int:
        """Get remaining requests for key.

        Args:
            key: Identifier for the client

        Returns:
            Number of remaining requests
        """
        now = time.time()

        if key not in self._requests:
            return self.max_requests

        # Count valid requests
        valid_count = len([
            t for t in self._requests[key]
            if now - t < self.window_seconds
        ])

        return max(0, self.max_requests - valid_count)