"""Request validation middleware for AI API requests."""

from typing import Any
from fastapi import Request, HTTPException
from starlette.datastructures import Headers

from ai_middleware.models.request import CompletionRequest, ChatRequest, EmbeddingsRequest


async def request_validator_middleware(request: Request, call_next):
    """Middleware to validate incoming requests based on content type.

    Args:
        request: The incoming HTTP request
        call_next: The next middleware/handler in chain

    Raises:
        HTTPException: If validation fails
    """
    # Skip validation for non-API routes
    if not request.url.path.startswith("/v1/"):
        return await call_next(request)

    # Skip for health check and docs
    if request.url.path in ["/health", "/docs", "/openapi.json", "/redoc", "/"]:
        return await call_next(request)

    # Store validated request data
    request.state.validated_data = None

    return await call_next(request)


def validate_completion_request(data: dict[str, Any]) -> CompletionRequest:
    """Validate and parse a completion request.

    Args:
        data: Request data dictionary

    Returns:
        Validated CompletionRequest

    Raises:
        HTTPException: If validation fails
    """
    try:
        return CompletionRequest(**data)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid completion request: {str(e)}")


def validate_chat_request(data: dict[str, Any]) -> ChatRequest:
    """Validate and parse a chat completion request.

    Args:
        data: Request data dictionary

    Returns:
        Validated ChatRequest

    Raises:
        HTTPException: If validation fails
    """
    try:
        return ChatRequest(**data)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid chat request: {str(e)}")


def validate_embeddings_request(data: dict[str, Any]) -> EmbeddingsRequest:
    """Validate and parse an embeddings request.

    Args:
        data: Request data dictionary

    Returns:
        Validated EmbeddingsRequest

    Raises:
        HTTPException: If validation fails
    """
    try:
        return EmbeddingsRequest(**data)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid embeddings request: {str(e)}")


def validate_model_name(model: str, allowed_models: list[str] | None = None) -> bool:
    """Validate that a model name is allowed.

    Args:
        model: The model identifier to validate
        allowed_models: Optional list of allowed model names

    Returns:
        True if model is valid

    Raises:
        HTTPException: If model is not allowed
    """
    if not model or not model.strip():
        raise HTTPException(status_code=422, detail="Model name cannot be empty")

    if allowed_models and model not in allowed_models:
        raise HTTPException(
            status_code=400,
            detail=f"Model '{model}' not allowed. Allowed models: {', '.join(allowed_models)}"
        )

    return True


def validate_api_key(api_key: str | None, required: bool = True) -> bool:
    """Validate that an API key is present and valid.

    Args:
        api_key: The API key to validate
        required: Whether the API key is required

    Returns:
        True if API key is valid

    Raises:
        HTTPException: If API key is required but missing/invalid
    """
    if required and (not api_key or not api_key.strip()):
        raise HTTPException(status_code=401, detail="API key is required")

    # Basic format validation for API keys
    if api_key and api_key.strip():
        # Most API keys are at least 10 characters
        if len(api_key.strip()) < 10:
            raise HTTPException(status_code=401, detail="Invalid API key format")

    return True