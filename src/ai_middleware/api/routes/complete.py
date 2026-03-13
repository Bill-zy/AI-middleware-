"""Completion API routes."""

from fastapi import APIRouter, HTTPException

from ai_middleware.models.request import CompletionRequest
from ai_middleware.models.response import CompletionResponse, UsageInfo
from ai_middleware.adapters.registry import ProviderRegistry
from ai_middleware.config.settings import get_settings

router = APIRouter()
settings = get_settings()


@router.post("/complete", response_model=CompletionResponse)
async def complete(request: CompletionRequest) -> CompletionResponse:
    """Complete a text prompt using an AI provider."""
    provider_name = request.provider or "openai"

    try:
        base_url = ""
        api_key = ""
        mock_mode = getattr(settings, "mock_mode", False)
        if provider_name == "openai":
            api_key = settings.openai_api_key
            base_url = settings.openai_base_url

        provider = ProviderRegistry.get(
            provider_name,
            api_key=api_key,
            base_url=base_url,
            mock_mode=mock_mode,
        )

        result = await provider.complete(
            prompt=request.prompt,
            model=request.model,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            top_p=request.top_p,
            stop=request.stop,
        )

        return CompletionResponse(
            model=request.model,
            text=result,
            usage=UsageInfo(
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
            ),
            finish_reason="stop",
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"Provider error: {str(e)} - {traceback.format_exc()}")