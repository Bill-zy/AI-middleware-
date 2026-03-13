"""Unified exception handling for the API."""

from typing import Any, Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException


class AIProviderError(Exception):
    """Base exception for AI provider errors."""

    def __init__(self, message: str, provider: str | None = None, status_code: int = 502):
        """Initialize the exception.

        Args:
            message: Error message
            provider: Provider name if applicable
            status_code: HTTP status code to return
        """
        self.message = message
        self.provider = provider
        self.status_code = status_code
        super().__init__(message)


class ProviderNotFoundError(AIProviderError):
    """Exception raised when a provider is not found."""

    def __init__(self, provider: str):
        """Initialize the exception.

        Args:
            provider: The provider that was not found
        """
        super().__init__(
            message=f"Provider '{provider}' not found",
            provider=provider,
            status_code=404,
        )


class ProviderAuthError(AIProviderError):
    """Exception raised when provider authentication fails."""

    def __init__(self, provider: str, message: str = "Invalid API key"):
        """Initialize the exception.

        Args:
            provider: Provider name
            message: Error message
        """
        super().__init__(
            message=f"{message} for provider '{provider}'",
            provider=provider,
            status_code=401,
        )


class ProviderRateLimitError(AIProviderError):
    """Exception raised when provider rate limit is exceeded."""

    def __init__(self, provider: str, retry_after: int | None = None):
        """Initialize the exception.

        Args:
            provider: Provider name
            retry_after: Seconds to wait before retrying
        """
        message = f"Rate limit exceeded for provider '{provider}'"
        if retry_after:
            message += f". Retry after {retry_after} seconds"
        super().__init__(
            message=message,
            provider=provider,
            status_code=429,
        )
        self.retry_after = retry_after


class ProviderTimeoutError(AIProviderError):
    """Exception raised when provider request times out."""

    def __init__(self, provider: str, timeout: float):
        """Initialize the exception.

        Args:
            provider: Provider name
            timeout: Timeout in seconds
        """
        super().__init__(
            message=f"Request to provider '{provider}' timed out after {timeout}s",
            provider=provider,
            status_code=504,
        )


class InvalidModelError(AIProviderError):
    """Exception raised when an invalid model is requested."""

    def __init__(self, model: str, provider: str | None = None):
        """Initialize the exception.

        Args:
            model: Invalid model name
            provider: Provider name
        """
        message = f"Invalid model: '{model}'"
        if provider:
            message += f" for provider '{provider}'"
        super().__init__(
            message=message,
            provider=provider,
            status_code=400,
        )
        self.model = model


class QuotaExceededError(AIProviderError):
    """Exception raised when quota is exceeded."""

    def __init__(self, provider: str, quota_type: str = "tokens"):
        """Initialize the exception.

        Args:
            provider: Provider name
            quota_type: Type of quota (tokens, requests, etc.)
        """
        super().__init__(
            message=f"{quota_type.capitalize()} quota exceeded for provider '{provider}'",
            provider=provider,
            status_code=402,
        )


class ValidationError(Exception):
    """Custom validation error for request data."""

    def __init__(self, message: str, field: str | None = None):
        """Initialize the exception.

        Args:
            message: Error message
            field: Field that failed validation
        """
        self.message = message
        self.field = field
        super().__init__(message)


async def ai_provider_exception_handler(request: Request, exc: AIProviderError) -> JSONResponse:
    """Handler for AI provider errors.

    Args:
        request: The failed request
        exc: The exception

    Returns:
        JSON error response
    """
    headers = {}
    if isinstance(exc, ProviderRateLimitError) and exc.retry_after:
        headers["Retry-After"] = str(exc.retry_after)

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "type": exc.__class__.__name__,
                "message": exc.message,
                "provider": exc.provider,
            }
        },
        headers=headers,
    )


async def validation_exception_handler(request: Request, exc: ValidationError) -> JSONResponse:
    """Handler for validation errors.

    Args:
        request: The failed request
        exc: The exception

    Returns:
        JSON error response
    """
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "type": "ValidationError",
                "message": exc.message,
                "field": exc.field,
            }
        },
    )


async def starlette_http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    """Handler for Starlette HTTP exceptions.

    Args:
        request: The failed request
        exc: The exception

    Returns:
        JSON error response
    """
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "type": "HTTPException",
                "message": str(exc.detail),
            }
        },
    )


async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handler for request validation errors.

    Args:
        request: The failed request
        exc: The exception

    Returns:
        JSON error response
    """
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
        errors.append({
            "field": field,
            "message": error["msg"],
            "type": error["type"],
        })

    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "type": "RequestValidationError",
                "message": "Request validation failed",
                "details": errors,
            }
        },
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handler for generic exceptions.

    Args:
        request: The failed request
        exc: The exception

    Returns:
        JSON error response
    """
    # Don't expose internal errors in production
    import os
    is_debug = os.environ.get("DEBUG", "").lower() == "true"

    error_content = {
        "error": {
            "type": exc.__class__.__name__,
            "message": "Internal server error",
        }
    }

    if is_debug:
        import traceback
        error_content["error"]["detail"] = str(exc)
        error_content["error"]["traceback"] = traceback.format_exc()

    return JSONResponse(
        status_code=500,
        content=error_content,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers with the FastAPI app.

    Args:
        app: The FastAPI application
    """
    # Custom exceptions
    app.add_exception_handler(AIProviderError, ai_provider_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)

    # Starlette/FastAPI built-ins
    app.add_exception_handler(StarletteHTTPException, starlette_http_exception_handler)
    app.add_exception_handler(RequestValidationError, request_validation_exception_handler)

    # Generic exception (must be last)
    app.add_exception_handler(Exception, generic_exception_handler)