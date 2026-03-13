"""Structured logging middleware using loguru."""

import time
import uuid
from contextvars import ContextVar
from typing import Any

from fastapi import Request, Response
from loguru import logger

from ai_middleware.config.settings import get_settings


# Context variable for request ID
request_id_var: ContextVar[str] = ContextVar("request_id", default="")


def get_request_id() -> str:
    """Get the current request ID from context.

    Returns:
        The request ID for the current request
    """
    return request_id_var.get()


def generate_request_id() -> str:
    """Generate a new unique request ID.

    Returns:
        A unique request identifier
    """
    return str(uuid.uuid4())[:8]


class LoggingMiddleware:
    """Middleware for structured request/response logging."""

    def __init__(self, app, log_bodies: bool = False, log_headers: bool = True):
        """Initialize the logging middleware.

        Args:
            app: The ASGI application
            log_bodies: Whether to log request/response bodies
            log_headers: Whether to log request/response headers
        """
        self.app = app
        self.log_bodies = log_bodies
        self.log_headers = log_headers

    async def __call__(self, scope, receive, send):
        """Process the request and log details.

        Args:
            scope: The ASGI scope
            receive: The ASGI receive
            send: The ASGI send
        """
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = generate_request_id()
        request_id_var.set(request_id)

        method = scope["method"]
        path = scope["path"]
        query_string = scope.get("query_string", b"").decode()

        # Build log extra
        extra = {
            "request_id": request_id,
            "method": method,
            "path": path,
        }

        if query_string:
            extra["query_string"] = query_string

        # Log incoming request
        logger.info(
            f"--> {method} {path}",
            extra=extra,
        )

        # Track timing
        start_time = time.perf_counter()

        # Create custom receive to read body
        body = b""
        status_code = 200

        async def receive_with_logging():
            nonlocal body
            message = await receive()
            if message["type"] == "http.request":
                body = message.get("body", b"")
            return message

        # Create custom send to capture status
        async def send_with_logging(message):
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message.get("status", 200)
            await send(message)

        # Process request
        try:
            await self.app(scope, receive_with_logging, send_with_logging)
            duration_ms = (time.perf_counter() - start_time) * 1000

            # Log response
            extra["status_code"] = status_code
            extra["duration_ms"] = round(duration_ms, 2)

            logger.info(
                f"<-- {method} {path} {status_code} {duration_ms:.2f}ms",
                extra=extra,
            )

        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000

            extra["status_code"] = 500
            extra["duration_ms"] = round(duration_ms, 2)
            extra["error"] = str(e)

            logger.error(
                f"<-- {method} {path} 500 {duration_ms:.2f}ms - Error: {e}",
                extra=extra,
            )
            raise


def log_request(request: Request, extra: dict[str, Any] | None = None) -> None:
    """Log an incoming request with structured data.

    Args:
        request: The FastAPI request
        extra: Additional fields to log
    """
    log_data = {
        "request_id": get_request_id(),
        "method": request.method,
        "path": str(request.url.path),
        "client": request.client.host if request.client else "unknown",
    }

    if request.query_params:
        log_data["query_params"] = dict(request.query_params)

    if extra:
        log_data.update(extra)

    logger.info(f"Request: {request.method} {request.url.path}", extra=log_data)


def log_response(
    response: Response | dict,
    duration_ms: float,
    extra: dict[str, Any] | None = None,
) -> None:
    """Log a response with structured data.

    Args:
        response: The FastAPI response or response data
        duration_ms: Request duration in milliseconds
        extra: Additional fields to log
    """
    status_code = getattr(response, "status_code", 200) if isinstance(response, Response) else 200

    log_data = {
        "request_id": get_request_id(),
        "status_code": status_code,
        "duration_ms": round(duration_ms, 2),
    }

    if extra:
        log_data.update(extra)

    logger.info(f"Response: {status_code} ({duration_ms:.2f}ms)", extra=log_data)


def log_provider_call(
    provider: str,
    model: str,
    operation: str,
    duration_ms: float,
    success: bool = True,
    error: str | None = None,
) -> None:
    """Log an AI provider API call.

    Args:
        provider: The provider name
        model: The model identifier
        operation: The operation type (completion/chat/embeddings)
        duration_ms: Call duration in milliseconds
        success: Whether the call succeeded
        error: Error message if failed
    """
    log_data = {
        "request_id": get_request_id(),
        "provider": provider,
        "model": model,
        "operation": operation,
        "duration_ms": round(duration_ms, 2),
        "success": success,
    }

    if error:
        log_data["error"] = error

    if success:
        logger.info(
            f"Provider call: {provider}/{model} {operation} ({duration_ms:.2f}ms)",
            extra=log_data,
        )
    else:
        logger.error(
            f"Provider call failed: {provider}/{model} {operation} - {error}",
            extra=log_data,
        )


def configure_logging(debug: bool = False, log_file: str | None = None) -> None:
    """Configure loguru with custom format and handlers.

    Args:
        debug: Enable debug level logging
        log_file: Optional file path for logging
    """
    settings = get_settings()

    # Remove default handler
    logger.remove()

    # Console output
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{extra[request_id]:<8}</cyan> | "
        "<level>{message}</level>"
    )

    logger.add(
        lambda msg: print(msg, end=""),
        format=log_format,
        level="DEBUG" if debug or settings.debug else "INFO",
        colorize=True,
    )

    # File output if specified
    if log_file:
        logger.add(
            log_file,
            format=log_format,
            level="DEBUG" if debug or settings.debug else "INFO",
            rotation="100 MB",
            retention="7 days",
            compression="zip",
        )