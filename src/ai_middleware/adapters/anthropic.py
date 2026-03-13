"""Anthropic provider implementation for AI Middleware."""

from typing import Any, AsyncGenerator

import httpx

from .base import BaseProvider


class AnthropicError(Exception):
    """Exception raised for Anthropic API errors."""

    pass


class AnthropicProvider(BaseProvider):
    """Anthropic API provider implementation."""

    BASE_URL = "https://api.anthropic.com/v1"

    SUPPORTED_MODELS = [
        "claude-3-5",
        "claude-3",
        "claude-2",
    ]

    def __init__(self, api_key: str, base_url: str = "", mock_mode: bool = False):
        """Initialize Anthropic provider.

        Args:
            api_key: Anthropic API key
            base_url: Optional custom base URL
            mock_mode: If True, return mock responses for testing
        """
        super().__init__(api_key, base_url or self.BASE_URL)
        self.mock_mode = mock_mode
        self.client = httpx.AsyncClient(
            timeout=60.0,
            follow_redirects=True,
        )

    def _get_headers(self) -> dict[str, str]:
        """Get request headers with authentication."""
        return {
            "x-api-key": self.api_key,
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01",
        }

    async def complete(self, prompt: str, **kwargs: Any) -> str:
        """Generate a text completion using Anthropic API.

        Args:
            prompt: The prompt to complete
            **kwargs: Additional parameters (model, max_tokens, temperature, etc.)

        Returns:
            Generated text completion
        """
        if self.mock_mode:
            return f"Mock response to: {prompt[:50]}..."

        model = kwargs.get("model", "claude-3")
        max_tokens = kwargs.get("max_tokens", 1024)
        temperature = kwargs.get("temperature", 0.7)

        payload: dict[str, Any] = {
            "model": model,
            "prompt": f"\n\nHuman: {prompt}\n\nAssistant:",
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        response = await self.client.post(
            f"{self.base_url}/completions",
            json=payload,
            headers=self._get_headers(),
        )

        if response.status_code != 200:
            raise AnthropicError(
                f"Anthropic API error: {response.status_code} - {response.text}"
            )

        data = response.json()
        return data["completion"]

    async def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Generate a chat completion using Anthropic API.

        Args:
            messages: List of chat messages with 'role' and 'content'
            **kwargs: Additional parameters (model, max_tokens, temperature, etc.)

        Returns:
            Generated chat response text
        """
        if self.mock_mode:
            last_msg = messages[-1].get("content", "") if messages else ""
            return f"Mock chat response: {last_msg[:50]}..."

        model = kwargs.get("model", "claude-3")
        max_tokens = kwargs.get("max_tokens", 1024)
        temperature = kwargs.get("temperature", 0.7)

        # Convert messages to Anthropic format
        prompt = "\n\n".join(
            f"{msg['role'].capitalize()}: {msg['content']}"
            for msg in messages
        )
        prompt += "\n\nAssistant:"

        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        response = await self.client.post(
            f"{self.base_url}/completions",
            json=payload,
            headers=self._get_headers(),
        )

        if response.status_code != 200:
            raise AnthropicError(
                f"Anthropic API error: {response.status_code} - {response.text}"
            )

        data = response.json()
        return data["completion"]

    async def stream(self, prompt: str, **kwargs: Any) -> AsyncGenerator[str, None]:
        """Generate a streaming text completion.

        Args:
            prompt: The prompt to complete
            **kwargs: Additional parameters

        Yields:
            Text chunks as they are generated
        """
        if self.mock_mode:
            yield f"Mock response to: {prompt[:50]}..."
            return

        model = kwargs.get("model", "claude-3")
        max_tokens = kwargs.get("max_tokens", 1024)
        temperature = kwargs.get("temperature", 0.7)

        payload = {
            "model": model,
            "prompt": f"\n\nHuman: {prompt}\n\nAssistant:",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }

        async with self.client.stream(
            "POST",
            f"{self.base_url}/completions",
            json=payload,
            headers=self._get_headers(),
        ) as response:
            if response.status_code != 200:
                raise AnthropicError(
                    f"Anthropic API error: {response.status_code}"
                )

            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    import json
                    chunk = json.loads(data)
                    if "completion" in chunk:
                        yield chunk["completion"]

    async def chat_stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncGenerator[str, None]:
        """Generate a streaming chat completion using Anthropic API.

        Args:
            messages: List of chat messages with 'role' and 'content'
            **kwargs: Additional parameters (model, max_tokens, temperature, etc.)

        Yields:
            Text chunks as they are generated
        """
        if self.mock_mode:
            last_msg = messages[-1].get("content", "") if messages else ""
            for char in f"Mock chat response: {last_msg[:50]}...":
                yield char
                import asyncio
                await asyncio.sleep(0.01)
            return

        import json

        model = kwargs.get("model", "claude-3")
        max_tokens = kwargs.get("max_tokens", 1024)
        temperature = kwargs.get("temperature", 0.7)

        # Convert messages to Anthropic format
        prompt = "\n\n".join(
            f"{msg['role'].capitalize()}: {msg['content']}"
            for msg in messages
        )
        prompt += "\n\nAssistant:"

        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }

        async with self.client.stream(
            "POST",
            f"{self.base_url}/completions",
            json=payload,
            headers=self._get_headers(),
        ) as response:
            if response.status_code != 200:
                raise AnthropicError(
                    f"Anthropic API error: {response.status_code} - {response.text}"
                )

            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        if "completion" in chunk:
                            yield chunk["completion"]
                    except json.JSONDecodeError:
                        continue

    async def embed(
        self,
        input: str | list[str],
        model: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Generate embeddings using Anthropic API.

        Args:
            input: Text or list of texts to embed
            model: The embedding model to use
            **kwargs: Additional parameters

        Returns:
            Dict with embedding data
        """
        if self.mock_mode:
            texts = [input] if isinstance(input, str) else input
            mock_embeddings = []
            for _ in texts:
                mock_embeddings.append([0.1] * 1024)
            return {
                "data": [
                    {"embedding": emb, "index": i}
                    for i, emb in enumerate(mock_embeddings)
                ],
                "model": model,
            }

        texts = [input] if isinstance(input, str) else input

        payload: dict[str, Any] = {
            "model": model,
            "texts": texts,
        }

        response = await self.client.post(
            f"{self.base_url}/embeddings",
            json=payload,
            headers=self._get_headers(),
        )

        if response.status_code != 200:
            raise AnthropicError(
                f"Anthropic API error: {response.status_code} - {response.text}"
            )

        return response.json()

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()

    async def __aenter__(self) -> "AnthropicProvider":
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        await self.close()