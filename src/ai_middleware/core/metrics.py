"""Prometheus metrics for AI Middleware."""

from prometheus_client import Counter, Histogram, Gauge
from typing import Any


# Define metrics
requests_total = Counter(
    "ai_middleware_requests_total",
    "Total number of requests",
    ["provider", "model", "endpoint", "status"],
)

errors_total = Counter(
    "ai_middleware_errors_total",
    "Total number of errors",
    ["provider", "error_type", "endpoint"],
)

request_duration_seconds = Histogram(
    "ai_middleware_request_duration_seconds",
    "Request duration in seconds",
    ["provider", "model", "endpoint"],
    buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0),
)

tokens_used_total = Counter(
    "ai_middleware_tokens_used_total",
    "Total number of tokens used",
    ["provider", "model", "api_key_hash", "token_type"],
)

active_requests = Gauge(
    "ai_middleware_active_requests",
    "Number of active requests",
    ["provider", "endpoint"],
)

# In-memory storage for usage stats (can be replaced with Redis)
_usage_stats: dict[str, dict[str, Any]] = {}
_api_key_usage: dict[str, dict[str, Any]] = {}


def record_request(
    provider: str,
    model: str,
    endpoint: str,
    status: int = 200,
) -> None:
    """Record a request in metrics.

    Args:
        provider: Provider name (openai, anthropic, local)
        model: Model identifier
        endpoint: API endpoint
        status: HTTP status code
    """
    requests_total.labels(
        provider=provider,
        model=model,
        endpoint=endpoint,
        status=str(status),
    ).inc()


def record_error(
    provider: str,
    error_type: str,
    endpoint: str,
) -> None:
    """Record an error in metrics.

    Args:
        provider: Provider name
        error_type: Type of error
        endpoint: API endpoint
    """
    errors_total.labels(
        provider=provider,
        error_type=error_type,
        endpoint=endpoint,
    ).inc()


def record_duration(
    provider: str,
    model: str,
    endpoint: str,
    duration: float,
) -> None:
    """Record request duration.

    Args:
        provider: Provider name
        model: Model identifier
        endpoint: API endpoint
        duration: Duration in seconds
    """
    request_duration_seconds.labels(
        provider=provider,
        model=model,
        endpoint=endpoint,
    ).observe(duration)


def record_usage(
    provider: str,
    model: str,
    api_key_hash: str,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
) -> None:
    """Record token usage.

    Args:
        provider: Provider name
        model: Model identifier
        api_key_hash: Hashed API key for identification
        prompt_tokens: Number of prompt tokens
        completion_tokens: Number of completion tokens
    """
    if prompt_tokens > 0:
        tokens_used_total.labels(
            provider=provider,
            model=model,
            api_key_hash=api_key_hash,
            token_type="prompt",
        ).inc(prompt_tokens)

    if completion_tokens > 0:
        tokens_used_total.labels(
            provider=provider,
            model=model,
            api_key_hash=api_key_hash,
            token_type="completion",
        ).inc(completion_tokens)

    # Also track in memory for usage stats
    key = f"{provider}:{model}:{api_key_hash}"
    if key not in _usage_stats:
        _usage_stats[key] = {
            "provider": provider,
            "model": model,
            "api_key_hash": api_key_hash,
            "total_requests": 0,
            "total_prompt_tokens": 0,
            "total_completion_tokens": 0,
        }

    _usage_stats[key]["total_requests"] += 1
    _usage_stats[key]["total_prompt_tokens"] += prompt_tokens
    _usage_stats[key]["total_completion_tokens"] += completion_tokens


def get_provider_stats() -> dict[str, dict[str, Any]]:
    """Get usage statistics grouped by provider.

    Returns:
        Dictionary mapping provider names to stats
    """
    stats: dict[str, dict[str, Any]] = {}

    for key, data in _usage_stats.items():
        provider = data["provider"]
        if provider not in stats:
            stats[provider] = {
                "total_requests": 0,
                "total_prompt_tokens": 0,
                "total_completion_tokens": 0,
            }

        stats[provider]["total_requests"] += data["total_requests"]
        stats[provider]["total_prompt_tokens"] += data["total_prompt_tokens"]
        stats[provider]["total_completion_tokens"] += data["total_completion_tokens"]

    return stats


def track_api_key_usage(
    api_key: str,
    provider: str,
    model: str,
    request_count: int = 1,
    tokens: int = 0,
) -> None:
    """Track usage for a specific API key.

    Args:
        api_key: The API key (will be hashed)
        provider: Provider name
        model: Model identifier
        request_count: Number of requests
        tokens: Total tokens used
    """
    import hashlib

    api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()[:8]

    if api_key_hash not in _api_key_usage:
        _api_key_usage[api_key_hash] = {
            "provider": provider,
            "model": model,
            "total_requests": 0,
            "total_tokens": 0,
        }

    _api_key_usage[api_key_hash]["total_requests"] += request_count
    _api_key_usage[api_key_hash]["total_tokens"] += tokens


def get_usage_by_api_key(api_key: str) -> dict[str, Any]:
    """Get usage stats for a specific API key.

    Args:
        api_key: The API key (will be hashed for lookup)

    Returns:
        Usage statistics dictionary
    """
    import hashlib

    api_key_hash = hashlib.sha256(api_key.encode()).hexdigest()[:8]

    return _api_key_usage.get(api_key_hash, {
        "total_requests": 0,
        "total_tokens": 0,
    })


def get_all_api_key_usage() -> dict[str, dict[str, Any]]:
    """Get usage stats for all API keys.

    Returns:
        Dictionary mapping api_key_hash to usage stats
    """
    return _api_key_usage.copy()


# Context manager for tracking active requests
class RequestTracker:
    """Context manager for tracking request metrics."""

    def __init__(self, provider: str, endpoint: str, model: str = ""):
        """Initialize request tracker.

        Args:
            provider: Provider name
            endpoint: API endpoint
            model: Model identifier
        """
        self.provider = provider
        self.endpoint = endpoint
        self.model = model
        self.start_time = 0.0

    async def __aenter__(self):
        """Start tracking request."""
        import time
        self.start_time = time.time()
        active_requests.labels(
            provider=self.provider,
            endpoint=self.endpoint,
        ).inc()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Finish tracking request."""
        import time
        duration = time.time() - self.start_time

        active_requests.labels(
            provider=self.provider,
            endpoint=self.endpoint,
        ).dec()

        # Record duration
        if self.model:
            record_duration(self.provider, self.model, self.endpoint, duration)

        # Record error if exception occurred
        if exc_type is not None:
            record_error(
                self.provider,
                exc_type.__name__,
                self.endpoint,
            )

        return False  # Don't suppress exceptions