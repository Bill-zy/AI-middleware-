"""Pydantic request models for AI API calls."""

from pydantic import BaseModel, Field
from typing import Optional


class AIRequest(BaseModel):
    """Base request model for AI API calls."""

    model: str = Field(default="gpt-4-turbo", description="Model identifier")
    provider: Optional[str] = Field(default=None, description="Provider name (openai/anthropic/local)")


class CompletionRequest(AIRequest):
    """Request model for text completion API."""

    prompt: str = Field(..., description="The prompt to complete")
    max_tokens: int = Field(default=1000, ge=1, le=32000, description="Maximum tokens to generate")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Sampling temperature")
    top_p: float = Field(default=1.0, ge=0.0, le=1.0, description="Nucleus sampling parameter")
    top_k: int = Field(default=0, ge=0, description="Top-k sampling parameter")
    stop: Optional[list[str]] = Field(default=None, description="Stop sequences")
    stream: bool = Field(default=False, description="Enable streaming response")
    presence_penalty: float = Field(default=0.0, ge=-2.0, le=2.0, description="Presence penalty")
    frequency_penalty: float = Field(default=0.0, ge=-2.0, le=2.0, description="Frequency penalty")
    logprobs: Optional[int] = Field(default=None, ge=1, le=20, description="Logprobs to return")


class ChatMessage(BaseModel):
    """Chat message model."""

    role: str = Field(..., description="Message role (system/user/assistant)")
    content: str = Field(..., description="Message content")


class ChatRequest(AIRequest):
    """Request model for chat completion API."""

    messages: list[ChatMessage] = Field(..., min_length=1, description="List of chat messages")
    max_tokens: int = Field(default=1000, ge=1, le=32000, description="Maximum tokens to generate")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Sampling temperature")
    top_p: float = Field(default=1.0, ge=0.0, le=1.0, description="Nucleus sampling parameter")
    top_k: int = Field(default=0, ge=0, description="Top-k sampling parameter")
    stop: Optional[list[str]] = Field(default=None, description="Stop sequences")
    stream: bool = Field(default=False, description="Enable streaming response")
    presence_penalty: float = Field(default=0.0, ge=-2.0, le=2.0, description="Presence penalty")
    frequency_penalty: float = Field(default=0.0, ge=-2.0, le=2.0, description="Frequency penalty")
    logprobs: Optional[int] = Field(default=None, ge=1, le=20, description="Logprobs to return")
    seed: Optional[int] = Field(default=None, description="Random seed for reproducibility")


class EmbeddingsRequest(BaseModel):
    """Request model for embeddings API."""

    model: str = Field(..., description="Embedding model identifier")
    input: str | list[str] = Field(..., description="Text or texts to embed")
    provider: Optional[str] = Field(default=None, description="Provider name (openai/anthropic)")
    encoding_format: str = Field(default="float", description="Encoding format (float/base64)")
    dimensions: Optional[int] = Field(default=None, ge=1, le=3072, description="Output dimensions")