"""Unit tests for exception handling."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_middleware.api.exceptions import (
    AIProviderError,
    ProviderNotFoundError,
    ProviderAuthError,
    ProviderRateLimitError,
    ProviderTimeoutError,
    InvalidModelError,
    QuotaExceededError,
    ValidationError,
    register_exception_handlers,
)


class TestAIProviderErrors:
    """Tests for AI provider exceptions."""

    def test_provider_not_found(self):
        """Test ProviderNotFoundError."""
        err = ProviderNotFoundError("openai")
        assert err.provider == "openai"
        assert err.status_code == 404
        assert "not found" in err.message.lower()

    def test_provider_auth_error(self):
        """Test ProviderAuthError."""
        err = ProviderAuthError("openai", "Invalid key")
        assert err.provider == "openai"
        assert err.status_code == 401

    def test_provider_rate_limit(self):
        """Test ProviderRateLimitError."""
        err = ProviderRateLimitError("openai", retry_after=60)
        assert err.provider == "openai"
        assert err.status_code == 429
        assert err.retry_after == 60

    def test_provider_timeout(self):
        """Test ProviderTimeoutError."""
        err = ProviderTimeoutError("openai", 30.0)
        assert err.provider == "openai"
        assert err.status_code == 504
        assert "timed out" in err.message.lower()

    def test_invalid_model(self):
        """Test InvalidModelError."""
        err = InvalidModelError("gpt-999", "openai")
        assert err.model == "gpt-999"
        assert err.status_code == 400
        assert "invalid" in err.message.lower()

    def test_quota_exceeded(self):
        """Test QuotaExceededError."""
        err = QuotaExceededError("openai", "requests")
        assert err.status_code == 402
        assert "quota" in err.message.lower()


class TestValidationError:
    """Tests for ValidationError."""

    def test_with_field(self):
        """Test ValidationError with field."""
        err = ValidationError("Invalid value", field="prompt")
        assert err.field == "prompt"
        assert err.message == "Invalid value"

    def test_without_field(self):
        """Test ValidationError without field."""
        err = ValidationError("Invalid value")
        assert err.field is None


class TestExceptionHandlers:
    """Tests for exception handler registration."""

    def test_register_handlers(self):
        """Test that handlers can be registered without error."""
        app = FastAPI()

        # This should not raise
        register_exception_handlers(app)

        # Verify app has exception handlers
        assert len(app.exception_handlers) > 0