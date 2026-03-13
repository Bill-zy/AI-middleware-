"""Chat completion API routes."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ai_middleware.models.request import ChatRequest, ChatMessage
from ai_middleware.models.response import ChatResponse, ChatChoice, ChatMessage as RespChatMessage, UsageInfo
from ai_middleware.adapters.registry import ProviderRegistry
from ai_middleware.config.settings import get_settings
import json


router = APIRouter()
settings = get_settings()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """Complete a chat conversation using an AI provider.

    Args:
        request: The chat completion request

    Returns:
        ChatResponse with completion choices

    Raises:
        HTTPException: On validation or provider errors
    """
    provider_name = request.provider or "openai"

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
        elif provider_name == "local":
            api_key = ""
            base_url = settings.local_provider_url

        provider = ProviderRegistry.get(
            provider_name,
            api_key=api_key,
            base_url=base_url,
            mock_mode=mock_mode,
        )

        # Convert to dict format for provider
        messages = [{"role": m.role, "content": m.content} for m in request.messages]

        # Call the provider
        result_text = await provider.chat(
            messages=messages,
            model=request.model,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            top_p=request.top_p,
            stop=request.stop,
        )

        # Build response - provider.chat returns just the text
        choices = [
            ChatChoice(
                index=0,
                message=RespChatMessage(
                    role="assistant",
                    content=result_text,
                ),
                finish_reason="stop",
            )
        ]

        return ChatResponse(
            id=f"chat-completion-{id(request)}",
            model=request.model,
            choices=choices,
            usage=UsageInfo(
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
            ),
            seed=request.seed,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"Provider error: {str(e)}\n{traceback.format_exc()}")


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream chat completions using an AI provider.

    Args:
        request: The chat completion request

    Returns:
        Server-sent events stream
    """
    provider_name = request.provider or "openai"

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
        elif provider_name == "local":
            api_key = ""
            base_url = settings.local_provider_url

        provider = ProviderRegistry.get(
            provider_name,
            api_key=api_key,
            base_url=base_url,
            mock_mode=mock_mode,
        )

        # Convert to dict format for provider
        messages = [{"role": m.role, "content": m.content} for m in request.messages]

        async def generate():
            try:
                async for chunk in provider.chat_stream(
                    messages=messages,
                    model=request.model,
                    max_tokens=request.max_tokens,
                    temperature=request.temperature,
                    top_p=request.top_p,
                    stop=request.stop,
                ):
                    # Send chunk as SSE (Server-Sent Events)
                    data = json.dumps({"content": chunk})
                    yield f"data: {data}\n\n"

                # Signal completion
                yield "data: [DONE]\n\n"

            except Exception as e:
                error_data = json.dumps({"error": str(e)})
                yield f"data: {error_data}\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import traceback
        raise HTTPException(status_code=500, detail=f"Provider error: {str(e)}\n{traceback.format_exc()}")