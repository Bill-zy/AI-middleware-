"""Base provider abstract class for AI Middleware."""

from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator


class BaseProvider(ABC):
    """Abstract base class for AI providers."""

    BASE_URL: str = ""
    SUPPORTED_MODELS: list[str] = []

    def __init__(self, api_key: str, base_url: str = ""):
        """Initialize the provider with API credentials.

        Args:
            api_key: API key for authentication
            base_url: Base URL for API endpoints
        """
        self.api_key = api_key
        self.base_url = base_url or self.BASE_URL

    @property
    def supported_models(self) -> list[str]:
        """Return list of supported models."""
        return self.SUPPORTED_MODELS

    @abstractmethod
    async def complete(self, prompt: str, **kwargs: Any) -> str:
        """Generate a text completion.

        Args:
            prompt: The prompt to complete
            **kwargs: Additional provider-specific parameters

        Returns:
            Generated text completion
        """
        ...

    @abstractmethod
    async def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Generate a chat completion.

        Args:
            messages: List of chat messages with 'role' and 'content'
            **kwargs: Additional provider-specific parameters

        Returns:
            Generated chat response text
        """
        ...

    async def stream(self, prompt: str, **kwargs: Any) -> AsyncGenerator[str, None]:
        """Generate a streaming text completion.

        Args:
            prompt: The prompt to complete
            **kwargs: Additional provider-specific parameters

        Yields:
            Text chunks as they are generated
        """
        # Default implementation: yield full response at once
        result = await self.complete(prompt, **kwargs)
        yield result

    async def chat_stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncGenerator[str, None]:
        """Generate a streaming chat completion.

        Args:
            messages: List of chat messages with 'role' and 'content'
            **kwargs: Additional provider-specific parameters

        Yields:
            Text chunks as they are generated
        """
        # Default implementation: yield full response at once
        result = await self.chat(messages, **kwargs)
        yield result

    @abstractmethod
    async def embed(
        self,
        input: str | list[str],
        model: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Generate embeddings for text.

        Args:
            input: Text or list of texts to embed
            model: The embedding model to use
            **kwargs: Additional provider-specific parameters

        Returns:
            Dict with embedding data
        """
        ...