"""Embeddings API routes."""

from typing import Union
from fastapi import APIRouter, HTTPException

from ai_middleware.models.request import EmbeddingsRequest
from ai_middleware.models.response import EmbeddingsResponse, UsageInfo
from ai_middleware.adapters.registry import ProviderRegistry
from ai_middleware.config.settings import get_settings


router = APIRouter()
settings = get_settings()


@router.post("/embeddings", response_model=EmbeddingsResponse)
async def create_embeddings(request: EmbeddingsRequest) -> EmbeddingsResponse:
    """Generate embeddings for text using an AI provider.

    Args:
        request: The embeddings request

    Returns:
        EmbeddingsResponse with embedding vectors

    Raises:
        HTTPException: On validation or provider errors
    """
    provider_name = request.provider if hasattr(request, 'provider') and request.provider else "openai"

    try:
        mock_mode = getattr(settings, "mock_mode", False)
        api_key = ""
        base_url = ""

        if provider_name == "openai":
            api_key = settings.openai_api_key
            base_url = settings.openai_base_url
        elif provider_name == "anthropic":
            api_key = settings.anthropic_api_key
            base_url = settings.anthropic_base_url

        provider = ProviderRegistry.get(
            provider_name,
            api_key=api_key,
            base_url=base_url,
            mock_mode=mock_mode,
        )

        # Prepare input
        text_input = request.input
        is_batch = isinstance(text_input, list)

        # Call the provider
        result = await provider.embed(
            input=text_input,
            model=request.model,
            encoding_format=request.encoding_format,
            dimensions=request.dimensions,
        )

        # Build response
        embedding_data = []
        embeddings = result.get("data", [])

        for i, emb in enumerate(embeddings):
            if isinstance(emb, dict):
                embedding_data.append({
                    "index": emb.get("index", i),
                    "embedding": emb.get("embedding", []),
                    "object": emb.get("object", "embedding"),
                })
            else:
                # Direct embedding value
                embedding_data.append({
                    "index": i,
                    "embedding": emb,
                    "object": "embedding",
                })

        usage_data = result.get("usage", {})
        return EmbeddingsResponse(
            model=request.model,
            data=embedding_data,
            usage=UsageInfo(
                prompt_tokens=usage_data.get("prompt_tokens", 0),
                completion_tokens=usage_data.get("completion_tokens", 0),
                total_tokens=usage_data.get("total_tokens", 0),
            ),
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"Provider error: {str(e)}\n{traceback.format_exc()}")