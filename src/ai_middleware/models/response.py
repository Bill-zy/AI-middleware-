"""Pydantic response models for AI API calls."""

from pydantic import BaseModel, Field
from typing import Optional


class UsageInfo(BaseModel):
    """Token usage information."""

    prompt_tokens: int = Field(default=0, ge=0, description="Number of tokens in prompt")
    completion_tokens: int = Field(default=0, ge=0, description="Number of tokens in completion")
    total_tokens: int = Field(default=0, ge=0, description="Total number of tokens")


class AIResponse(BaseModel):
    """Base response model for AI API calls."""

    id: str = Field(default="", description="Unique response identifier")
    model: str = Field(..., description="Model used for generation")
    usage: UsageInfo = Field(default_factory=UsageInfo, description="Token usage information")


class CompletionResponse(AIResponse):
    """Response model for text completion API."""

    text: str = Field(..., description="Generated text completion")
    finish_reason: str = Field(default="stop", description="Reason for completion (stop/length/error)")
    seed: Optional[int] = Field(default=None, description="Random seed used")
    logprobs: Optional[dict] = Field(default=None, description="Log probabilities if requested")


class ChatMessage(BaseModel):
    """Chat message model."""

    role: str = Field(..., description="Message role (system/user/assistant)")
    content: str = Field(..., description="Message content")


class ChatChoice(BaseModel):
    """Chat completion choice."""

    index: int = Field(..., ge=0, description="Choice index")
    message: ChatMessage = Field(..., description="Chat message")
    finish_reason: str = Field(default="stop", description="Reason for completion")


class ChatResponse(AIResponse):
    """Response model for chat completion API."""

    choices: list[ChatChoice] = Field(..., description="List of completion choices")
    seed: Optional[int] = Field(default=None, description="Random seed used")
    system_fingerprint: Optional[str] = Field(default=None, description="System fingerprint")


class EmbeddingsResponse(BaseModel):
    """Response model for embeddings API."""

    model: str = Field(..., description="Embedding model used")
    data: list[dict[str, str | list[float] | int]] = Field(
        ...,
        description="List of embedding results with index and embedding vector"
    )
    usage: UsageInfo = Field(default_factory=UsageInfo, description="Token usage information")