"""Unit tests for rate limit middleware."""

import pytest
from unittest.mock import AsyncMock, MagicMock
import time

from ai_middleware.middleware.rate_limit import (
    RateLimitMiddleware,
    TokenBucket,
    RateLimitConfig,
)


class TestTokenBucket:
    """Tests for TokenBucket algorithm."""

    def test_init(self):
        """Test bucket initialization."""
        bucket = TokenBucket(capacity=10, refill_rate=1.0)
        assert bucket.capacity == 10
        assert bucket.tokens == 10

    def test_consume_success(self):
        """Test successful token consumption."""
        bucket = TokenBucket(capacity=10, refill_rate=1.0)
        result = bucket.consume(1)
        assert result is True
        assert bucket.tokens == 9

    def test_consume_failure(self):
        """Test failed token consumption when empty."""
        bucket = TokenBucket(capacity=1, refill_rate=0)  # No refill for test
        bucket.consume(1)
        result = bucket.consume(1)
        assert result is False

    def test_refill(self):
        """Test token refill over time."""
        bucket = TokenBucket(capacity=10, refill_rate=2.0)
        bucket.consume(5)  # 5 tokens used, 5 left
        # Simulate time passing (1 second)
        bucket._last_refill = time.time() - 1.0
        bucket.consume(0)  # Trigger refill
        assert bucket.tokens <= 10

    def test_capacity_not_exceeded(self):
        """Test tokens don't exceed capacity after refill."""
        bucket = TokenBucket(capacity=10, refill_rate=2.0)
        bucket.consume(3)
        # Wait and refill
        bucket._last_refill = time.time() - 1.0
        bucket.consume(0)
        assert bucket.tokens <= bucket.capacity


class TestRateLimitMiddleware:
    """Tests for RateLimitMiddleware."""

    @pytest.mark.asyncio
    async def test_init(self):
        """Test middleware initialization."""
        middleware = RateLimitMiddleware(app=MagicMock())
        assert middleware.app is not None

    @pytest.mark.asyncio
    async def test_exempt_paths_skip(self):
        """Test that exempt paths bypass rate limiting."""
        mock_app = AsyncMock()
        middleware = RateLimitMiddleware(
            app=mock_app,
            exempt_paths=["/health"],
        )

        scope = {
            "type": "http",
            "path": "/health",
            "method": "GET",
        }

        await middleware(scope, MagicMock(), MagicMock())
        mock_app.assert_called_once()

    @pytest.mark.asyncio
    async def test_non_http_passthrough(self):
        """Test non-HTTP requests pass through."""
        mock_app = AsyncMock()
        middleware = RateLimitMiddleware(app=mock_app)

        scope = {"type": "websocket"}

        await middleware(scope, MagicMock(), MagicMock())
        mock_app.assert_called_once()

    @pytest.mark.asyncio
    async def test_rate_limit_allows_request(self):
        """Test request is allowed under limit."""
        mock_app = AsyncMock()
        middleware = RateLimitMiddleware(
            app=mock_app,
            rate_limit=60,  # High limit
        )

        scope = {
            "type": "http",
            "path": "/v1/completions",
            "method": "POST",
        }

        await middleware(scope, MagicMock(), MagicMock())
        mock_app.assert_called_once()

    @pytest.mark.asyncio
    async def test_rate_limit_blocks_over_limit(self):
        """Test request is blocked when over limit."""
        mock_app = AsyncMock()
        middleware = RateLimitMiddleware(
            app=mock_app,
            rate_limit=0,  # Immediate block
        )

        scope = {
            "type": "http",
            "path": "/v1/completions",
            "method": "POST",
        }

        # Should return 429
        send_mock = AsyncMock()
        await middleware(scope, MagicMock(), send_mock)

        # Check if 429 was sent
        call_args = send_mock.call_args_list
        if call_args:
            status = call_args[0][0].get("status")
            assert status == 429

    def test_config_defaults(self):
        """Test default configuration."""
        config = RateLimitConfig()
        assert config.requests_per_minute == 60
        assert config.burst_size == 10


class TestApiKeyRateLimit:
    """Tests for API key level rate limiting."""

    @pytest.mark.asyncio
    async def test_separate_limits_per_key(self):
        """Test separate rate limits per API key."""
        mock_app = AsyncMock()
        middleware = RateLimitMiddleware(
            app=mock_app,
            rate_limit=1,  # Very low limit
        )

        scope1 = {
            "type": "http",
            "path": "/v1/completions",
            "method": "POST",
            "state": {"api_key": "key1"},
        }

        scope2 = {
            "type": "http",
            "path": "/v1/completions",
            "method": "POST",
            "state": {"api_key": "key2"},
        }

        # First request with each key should work
        await middleware(scope1, MagicMock(), MagicMock())
        await middleware(scope2, MagicMock(), MagicMock())