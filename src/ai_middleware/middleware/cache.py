"""Cache middleware for AI Middleware."""

import json
from typing import Any

from ai_middleware.core.cache import CacheManager


class CacheMiddleware:
    """Middleware for caching AI provider responses."""

    def __init__(
        self,
        app,
        exempt_paths: list[str] | None = None,
        cache_manager: CacheManager | None = None,
    ):
        """Initialize cache middleware.

        Args:
            app: The ASGI application
            exempt_paths: List of paths to skip caching
            cache_manager: Optional cache manager instance
        """
        self.app = app
        self.exempt_paths = exempt_paths or [
            "/health",
            "/metrics",
            "/docs",
            "/openapi.json",
            "/redoc",
        ]
        self.cache_manager = cache_manager or CacheManager()

    async def __call__(self, scope, receive, send):
        """Process request with caching.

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

        # Only cache POST requests to specific endpoints
        method = scope.get("method", "GET")
        if method != "POST" or not self._is_cacheable_endpoint(path):
            await self.app(scope, receive, send)
            return

        # Check if we should cache this request
        if not self._should_cache_request(scope):
            await self.app(scope, receive, send)
            return

        # Extract request info for cache key
        cache_key = self._generate_cache_key(scope)
        if not cache_key:
            await self.app(scope, receive, send)
            return

        # Try to get from cache
        cached_response = await self.cache_manager.get(cache_key)
        if cached_response:
            # Return cached response
            await self._send_cached_response(cached_response, send)
            return

        # No cache hit - proceed with request and capture response
        await self._process_with_caching(scope, receive, send, cache_key)

    def _is_cacheable_endpoint(self, path: str) -> bool:
        """Check if endpoint is cacheable."""
        cacheable_prefixes = [
            "/v1/completions",
            "/v1/chat/completions",
            "/v1/embeddings",
        ]
        return any(path.startswith(prefix) for prefix in cacheable_prefixes)

    def _should_cache_request(self, scope: dict) -> bool:
        """Check if request should be cached based on headers."""
        headers = dict(scope.get("headers", []))
        cache_control = headers.get(b"cache-control", b"").decode("utf-8", errors="ignore")

        # Don't cache if no-cache is set
        if "no-cache" in cache_control.lower():
            return False

        return True

    def _generate_cache_key(self, scope: dict) -> str | None:
        """Generate cache key from request scope."""
        try:
            # Extract provider and model from request body
            # This is a simplified version - in production you'd parse the body
            headers = dict(scope.get("headers", []))

            # Get request body for key generation
            body = scope.get("cache_request_body")
            if not body:
                return None

            # Parse request to get provider, model, prompt
            import json
            request_data = json.loads(body) if isinstance(body, (str, bytes)) else body

            if isinstance(request_data, dict):
                provider = request_data.get("provider", "openai")
                model = request_data.get("model", "gpt-3.5-turbo")
                prompt = request_data.get("prompt", "")
                messages = request_data.get("messages")

                # Extract additional params
                params = {}
                for key in ["temperature", "max_tokens", "top_p"]:
                    if key in request_data:
                        params[key] = request_data[key]

                return self.cache_manager.generate_key(
                    provider=provider,
                    model=model,
                    prompt=prompt,
                    messages=messages,
                    **params,
                )
        except Exception:
            pass

        return None

    async def _send_cached_response(self, cached: dict, send):
        """Send cached response."""
        # Send HTTP 200
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json")],
        })

        # Send cached body
        body = json.dumps(cached).encode()
        await send({
            "type": "http.response.body",
            "body": body,
        })

    async def _process_with_caching(self, scope, receive, send, cache_key: str):
        """Process request and cache the response."""
        # This is a simplified implementation
        # In production, you'd need to capture the response from the app associative arrays
        # For now, just pass through
        await self.app(scope, receive, send)