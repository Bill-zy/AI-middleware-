"""Retry middleware for AI Middleware using exponential backoff."""

import asyncio
from dataclasses import dataclass
from typing import Any

from ai_middleware.middleware.auth import JWTValidationError


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""

    max_attempts: int = 3
    wait_exponential_multiplier: float = 1.0  # Base wait in seconds
    wait_exponential_max: int = 60  # Max wait cap in seconds
    retry_on_status_codes: list[int] = None

    def __post_init__(self):
        if self.retry_on_status_codes is None:
            self.retry_on_status_codes = [429, 500, 502, 503, 504]


def should_retry_exception(exception: Exception) -> bool:
    """Determine if an exception should trigger a retry.

    Args:
        exception: The exception that was raised

    Returns:
        True if the operation should be retried
    """
    # Don't retry on client errors (auth, validation, etc.)
    if isinstance(exception, (JWTValidationError, ValueError, TypeError)):
        return False

    # Don't retry on timeout (usually indicates persistent issue)
    if isinstance(exception, asyncio.TimeoutError):
        return False

    # Retry on most other exceptions
    return True


class RetryMiddleware:
    """Middleware for retrying failed requests with exponential backoff."""

    def __init__(
        self,
        app,
        max_attempts: int | None = None,
        wait_exponential_multiplier: float = 1.0,
        wait_exponential_max: int = 60,
        retry_on_status_codes: list[int] | None = None,
        exempt_paths: list[str] | None = None,
    ):
        """Initialize retry middleware.

        Args:
            app: The ASGI application
            max_attempts: Maximum number of retry attempts
            wait_exponential_multiplier: Base wait time (seconds)
            wait_exponential_max: Maximum wait time cap
            retry_on_status_codes: HTTP status codes to retry on
            exempt_paths: Paths that skip retry logic
        """
        self.app = app

        self.config = RetryConfig(
            max_attempts=max_attempts or 3,
            wait_exponential_multiplier=wait_exponential_multiplier,
            wait_exponential_max=wait_exponential_max,
            retry_on_status_codes=retry_on_status_codes,
        )

        self.exempt_paths = exempt_paths or [
            "/health",
            "/metrics",
            "/docs",
            "/openapi.json",
            "/redoc",
            "/",
        ]

    def _should_retry_status(self, status: int) -> bool:
        """Check if HTTP status should trigger retry."""
        return status in self.config.retry_on_status_codes

    def _calculate_wait(self, attempt: int) -> float:
        """Calculate wait time with exponential backoff.

        Args:
            attempt: The current attempt number (1-indexed)

        Returns:
            Wait time in seconds
        """
        import random

        # Exponential backoff: multiplier * (2 ** (attempt - 1))
        wait = self.config.wait_exponential_multiplier * (2 ** (attempt - 1))

        # Add jitter (±25%)
        jitter = wait * 0.25 * (2 * random.random() - 1)
        wait += jitter

        # Cap at max
        return min(wait, self.config.wait_exponential_max)

    async def __call__(self, scope, receive, send):
        """Process request with retry logic.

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

        attempt = 0
        last_status = None

        while attempt < self.config.max_attempts:
            attempt += 1

            # Create response buffer
            response_started = False
            response_body = b""
            status_code = 200

            async def send_wrapper(message):
                nonlocal response_started, response_body, status_code

                if message["type"] == "http.response.start":
                    response_started = True
                    status_code = message.get("status", 200)
                    await send(message)
                elif message["type"] == "http.response.body":
                    response_body += message.get("body", b"")
                    await send(message)

            # Attempt the request
            try:
                await self.app(scope, receive, send_wrapper)

                # Check if we should retry based on status
                if response_started and self._should_retry_status(status_code):
                    if attempt < self.config.max_attempts:
                        # Wait before retry
                        wait_time = self._calculate_wait(attempt)
                        await asyncio.sleep(wait_time)
                        continue

                # Success or non-retryable status
                return

            except Exception as e:
                # Check if exception is retryable
                if not should_retry_exception(e):
                    # Re-raise non-retryable exceptions
                    raise

                if attempt >= self.config.max_attempts:
                    raise

                # Wait before retry
                wait_time = self._calculate_wait(attempt)
                await asyncio.sleep(wait_time)

        # If we get here, all attempts failed
        if response_started:
            # Already started response, can't do much
            return

        # Send error response if no response was sent
        await send({
            "type": "http.response.start",
            "status": 503,
            "headers": [(b"content-type", b"application/json")],
        })
        await send({
            "type": "http.response.body",
            "body": b'{"detail": "Service unavailable after multiple attempts"}',
        })


class AsyncRetry:
    """Async retry decorator for functions."""

    def __init__(
        self,
        max_attempts: int = 3,
        wait_exponential_multiplier: float = 1.0,
        wait_exponential_max: int = 60,
        exceptions: tuple = (Exception,),
    ):
        """Initialize async retry decorator.

        Args:
            max_attempts: Maximum number of attempts
            wait_exponential_multiplier: Base wait time
            wait_exponential_max: Max wait cap
            exceptions: Tuple of exceptions to retry on
        """
        self.max_attempts = max_attempts
        self.wait_multiplier = wait_exponential_multiplier
        self.wait_max = wait_exponential_max
        self.exceptions = exceptions

    def _calculate_wait(self, attempt: int) -> float:
        """Calculate wait time with exponential backoff."""
        import random
        wait = self.wait_multiplier * (2 ** (attempt - 1))
        wait += wait * 0.25 * (2 * random.random() - 1)
        return min(wait, self.wait_max)

    async def __call__(self, func):
        """Wrap function with retry logic."""
        async def wrapper(*args, **kwargs):
            last_exception = None

            for attempt in range(1, self.max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except self.exceptions as e:
                    last_exception = e
                    if attempt < self.max_attempts:
                        wait_time = self._calculate_wait(attempt)
                        await asyncio.sleep(wait_time)

            raise last_exception

        return wrapper