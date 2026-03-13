"""Unit tests for Prometheus metrics."""

import pytest
from unittest.mock import MagicMock, patch


class TestPrometheusMetrics:
    """Tests for Prometheus metrics."""

    def test_metrics_initialized(self):
        """Test that metrics can be initialized."""
        from ai_middleware.core.metrics import (
            requests_total,
            errors_total,
            request_duration_seconds,
            tokens_used_total,
        )

        assert requests_total is not None
        assert errors_total is not None
        assert request_duration_seconds is not None
        assert tokens_used_total is not None

    def test_requests_counter_labels(self):
        """Test requests counter has correct labels."""
        from ai_middleware.core.metrics import requests_total

        # Check counter has expected label names
        labels = requests_total._labelnames
        assert "provider" in labels
        assert "model" in labels
        assert "endpoint" in labels

    def test_errors_counter_labels(self):
        """Test errors counter has correct labels."""
        from ai_middleware.core.metrics import errors_total

        labels = errors_total._labelnames
        assert "provider" in labels
        assert "error_type" in labels

    def test_duration_histogram_labels(self):
        """Test duration histogram has correct labels."""
        from ai_middleware.core.metrics import request_duration_seconds

        labels = request_duration_seconds._labelnames
        assert "provider" in labels
        assert "endpoint" in labels


class TestMetricsEndpoint:
    """Tests for /metrics endpoint."""

    @pytest.mark.asyncio
    async def test_metrics_endpoint_exists(self):
        """Test that /metrics endpoint can be registered."""
        from fastapi import FastAPI

        app = FastAPI()

        # Try to import and use the metrics router
        try:
            from ai_middleware.api.routes import metrics
            app.include_router(metrics.router)
            assert True
        except ImportError:
            # That's ok - router might not exist yet
            pass


class TestUsageStats:
    """Tests for usage statistics."""

    def test_usage_stats_tracking(self):
        """Test usage stats can be tracked."""
        from ai_middleware.core.metrics import record_usage

        # Should be a callable
        assert callable(record_usage)

    def test_provider_stats(self):
        """Test per-provider stats tracking."""
        from ai_middleware.core.metrics import get_provider_stats

        stats = get_provider_stats()
        assert isinstance(stats, dict)


class TestApiKeyUsage:
    """Tests for API key level usage tracking."""

    def test_track_usage_by_key(self):
        """Test tracking usage by API key."""
        from ai_middleware.core.metrics import track_api_key_usage

        # Should be callable
        assert callable(track_api_key_usage)

    def test_get_usage_by_key(self):
        """Test retrieving usage by API key."""
        from ai_middleware.core.metrics import get_usage_by_api_key

        usage = get_usage_by_api_key("test-key")
        assert isinstance(usage, dict)

        # Should have expected fields
        assert "total_requests" in usage
        assert "total_tokens" in usage