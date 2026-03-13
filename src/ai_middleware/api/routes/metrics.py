"""Metrics endpoint for Prometheus."""

from fastapi import APIRouter, Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

router = APIRouter(tags=["monitoring"])


@router.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint.

    Returns:
        Prometheus-formatted metrics
    """
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


@router.get("/stats/usage")
async def usage_stats():
    """Get usage statistics.

    Returns:
        JSON array of usage stats
    """
    from ai_middleware.core.metrics import get_provider_stats, get_all_api_key_usage

    return {
        "by_provider": get_provider_stats(),
        "by_api_key": get_all_api_key_usage(),
    }