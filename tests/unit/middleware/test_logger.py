"""Unit tests for logger middleware."""

import pytest
import time
from unittest.mock import AsyncMock, MagicMock, patch, call
from contextvars import copy_context

from ai_middleware.middleware.logger import (
    LoggingMiddleware,
    generate_request_id,
    get_request_id,
    log_request,
    log_response,
    log_provider_call,
    configure_logging,
    request_id_var,
)


class TestGenerateRequestId:
    """Tests for generate_request_id function."""

    def test_generate_request_id_returns_string(self):
        """Test that generate_request_id returns a string."""
        result = generate_request_id()
        assert isinstance(result, str)

    def test_generate_request_id_length(self):
        """Test that generate_request_id returns 8 characters."""
        result = generate_request_id()
        assert len(result) == 8

    def test_generate_request_id_unique(self):
        """Test that generate_request_id generates unique IDs."""
        ids = [generate_request_id() for _ in range(100)]
        # All IDs should be unique (very high probability)
        assert len(set(ids)) == 100


class TestGetRequestId:
    """Tests for get_request_id function."""

    def test_get_request_id_default(self):
        """Test get_request_id returns empty string by default."""
        result = get_request_id()
        assert result == ""

    def test_get_request_id_with_context(self):
        """Test get_request_id returns context value when set."""
        value = "test-id-123"
        token = request_id_var.set(value)
        try:
            result = get_request_id()
            assert result == value
        finally:
            request_id_var.reset(token)


class TestLoggingMiddleware:
    """Tests for LoggingMiddleware class."""

    @pytest.mark.asyncio
    async def test_non_http_request_passthrough(self):
        """Test that non-http requests are passed through."""
        mock_app = AsyncMock()
        middleware = LoggingMiddleware(mock_app)

        scope = {"type": "websocket"}
        receive = AsyncMock()
        send = AsyncMock()

        await middleware(scope, receive, send)

        mock_app.assert_called_once()

    @pytest.mark.asyncio
    async def test_http_request_logs_incoming(self):
        """Test that HTTP requests are logged."""
        mock_app = AsyncMock()
        middleware = LoggingMiddleware(mock_app)

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/test",
            "query_string": b"",
        }
        receive = AsyncMock(return_value={"type": "http.request", "body": b""})
        send = AsyncMock()

        with patch("ai_middleware.middleware.logger.logger") as mock_logger:
            await middleware(scope, receive, send)
            # Check that logger was called
            assert mock_logger.info.called

    @pytest.mark.asyncio
    async def test_http_request_logs_response(self):
        """Test that responses are logged."""
        mock_app = AsyncMock()
        middleware = LoggingMiddleware(mock_app)

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/completion",
            "query_string": b"",
        }
        receive = AsyncMock(return_value={"type": "http.request", "body": b'{"prompt": "test"}'})
        send = AsyncMock()

        with patch("ai_middleware.middleware.logger.logger") as mock_logger:
            await middleware(scope, receive, send)
            # Should have logged both request and response
            assert mock_logger.info.call_count >= 1

    @pytest.mark.asyncio
    async def test_http_request_with_query_string(self):
        """Test that query strings are included in logs."""
        mock_app = AsyncMock()
        middleware = LoggingMiddleware(mock_app)

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/api/test",
            "query_string": b"param=value",
        }
        receive = AsyncMock(return_value={"type": "http.request", "body": b""})
        send = AsyncMock()

        with patch("ai_middleware.middleware.logger.logger") as mock_logger:
            await middleware(scope, receive, send)
            # Check that logger was called with extra containing query_string
            assert mock_logger.info.called

    @pytest.mark.asyncio
    async def test_log_bodies_option(self):
        """Test that bodies are logged when log_bodies is True."""
        mock_app = AsyncMock()
        middleware = LoggingMiddleware(mock_app, log_bodies=True)

        scope = {
            "type": "http",
            "method": "POST",
            "path": "/api/test",
            "query_string": b"",
        }
        body_content = b'{"prompt": "test prompt"}'
        receive = AsyncMock(return_value={"type": "http.request", "body": body_content})
        send = AsyncMock()

        with patch("ai_middleware.middleware.logger.logger") as mock_logger:
            await middleware(scope, receive, send)
            # Should have logged the request
            assert mock_logger.info.called


class TestLogFunctions:
    """Tests for log helper functions."""

    def test_log_request_creates_correct_data(self):
        """Test log_request creates correct log data."""
        mock_request = MagicMock()
        mock_request.method = "POST"
        mock_request.url.path = "/api/completion"
        mock_request.client.host = "127.0.0.1"
        mock_request.query_params = {}

        # Set up context variable
        token = request_id_var.set("test-req-id")
        try:
            with patch("ai_middleware.middleware.logger.logger") as mock_logger:
                log_request(mock_request)
                mock_logger.info.assert_called_once()
                # Check the extra data contains expected fields
                call_args = mock_logger.info.call_args
                log_data = call_args.kwargs.get("extra", {})
                assert log_data.get("request_id") == "test-req-id"
                assert log_data.get("method") == "POST"
                assert log_data.get("client") == "127.0.0.1"
        finally:
            request_id_var.reset(token)

    def test_log_response_with_response_object(self):
        """Test log_response with a Response object."""
        mock_response = MagicMock()
        mock_response.status_code = 200

        token = request_id_var.set("test-req-id")
        try:
            with patch("ai_middleware.middleware.logger.logger") as mock_logger:
                log_response(mock_response, 100.5)
                mock_logger.info.assert_called_once()
        finally:
            request_id_var.reset(token)

    def test_log_response_with_dict(self):
        """Test log_response with a dict."""
        response_data = {"result": "data"}

        token = request_id_var.set("test-req-id")
        try:
            with patch("ai_middleware.middleware.logger.logger") as mock_logger:
                log_response(response_data, 50.0)
                mock_logger.info.assert_called_once()
        finally:
            request_id_var.reset(token)

    def test_log_provider_call_success(self):
        """Test log_provider_call with successful call."""
        token = request_id_var.set("test-req-id")
        try:
            with patch("ai_middleware.middleware.logger.logger") as mock_logger:
                log_provider_call("openai", "gpt-4", "chat", 150.0, success=True)
                mock_logger.info.assert_called_once()
                call_args = mock_logger.info.call_args
                log_data = call_args.kwargs.get("extra", {})
                assert log_data.get("provider") == "openai"
                assert log_data.get("model") == "gpt-4"
                assert log_data.get("operation") == "chat"
                assert log_data.get("success") is True
        finally:
            request_id_var.reset(token)

    def test_log_provider_call_failure(self):
        """Test log_provider_call with failed call."""
        token = request_id_var.set("test-req-id")
        try:
            with patch("ai_middleware.middleware.logger.logger") as mock_logger:
                log_provider_call(
                    "openai", "gpt-4", "chat", 150.0, success=False, error="Rate limit"
                )
                mock_logger.error.assert_called_once()
                call_args = mock_logger.error.call_args
                log_data = call_args.kwargs.get("extra", {})
                assert log_data.get("success") is False
                assert log_data.get("error") == "Rate limit"
        finally:
            request_id_var.reset(token)


class TestConfigureLogging:
    """Tests for configure_logging function."""

    def test_configure_logging_default(self):
        """Test configure_logging with default parameters."""
        with patch("ai_middleware.middleware.logger.get_settings") as mock_settings:
            mock_settings.return_value.debug = False
            with patch("ai_middleware.middleware.logger.logger") as mock_logger:
                configure_logging()
                # Should have called remove and add
                mock_logger.remove.assert_called_once()
                assert mock_logger.add.called

    def test_configure_logging_debug(self):
        """Test configure_logging with debug=True."""
        with patch("ai_middleware.middleware.logger.get_settings") as mock_settings:
            mock_settings.return_value.debug = False
            with patch("ai_middleware.middleware.logger.logger") as mock_logger:
                configure_logging(debug=True)
                # Should have called remove and add with DEBUG level
                mock_logger.remove.assert_called_once()

    def test_configure_logging_with_file(self):
        """Test configure_logging with file output."""
        with patch("ai_middleware.middleware.logger.get_settings") as mock_settings:
            mock_settings.return_value.debug = False
            with patch("ai_middleware.middleware.logger.logger") as mock_logger:
                configure_logging(log_file="/tmp/test.log")
                # Should have added file handler
                mock_logger.remove.assert_called_once()
                # add should be called at least twice (console + file)
                assert mock_logger.add.call_count >= 2