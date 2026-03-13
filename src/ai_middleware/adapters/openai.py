"""OpenAI provider implementation for AI Middleware."""

from typing import Any, AsyncGenerator

import httpx

from .base import BaseProvider


class OpenAIProvider(BaseProvider):
    """OpenAI API provider implementation."""

    BASE_URL = "https://api.openai.com/v1"

    SUPPORTED_MODELS = [
        "gpt-4",
        "gpt-4-turbo",
        "gpt-4-32k",
        "gpt-4-32k-completion",
        "gpt-3.5-turbo",
        "gpt-3.5-turbo-16k",
        "gpt-3.5-turbo-16k-completion",
        "text-davinci-003",
        "text-davinci-002",
        "MiniMax-M2.5",
        "Qwen3-Embedding-4B"
    ]

    def __init__(self, api_key: str, base_url: str = "", mock_mode: bool = False):
        """Initialize OpenAI provider.

        Args:
            api_key: OpenAI API key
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
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def complete(self, prompt: str, **kwargs: Any) -> str:
        """Generate a text completion using OpenAI API.

        Args:
            prompt: The prompt to complete
            **kwargs: Additional parameters (model, max_tokens, temperature, etc.)

        Returns:
            Generated text completion
        """
        # Mock mode for testing without API key
        if self.mock_mode:
            return f"Mock response to: {prompt[:50]}..."

        model = kwargs.get("model", "gpt-3.5-turbo")
        max_tokens = kwargs.get("max_tokens", 1000)
        temperature = kwargs.get("temperature", 0.7)
        top_p = kwargs.get("top_p", 1.0)
        stop = kwargs.get("stop")

        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
        }

        if stop:
            payload["stop"] = stop

        response = await self.client.post(
            f"{self.base_url}/completions",
            json=payload,
            headers=self._get_headers(),
        )

        if response.status_code != 200:
            raise OpenAIError(
                f"OpenAI API error: {response.status_code} - {response.text}"
            )

        data = response.json()
        return data["choices"][0]["text"]

    async def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Generate a chat completion using OpenAI API.

        Args:
            messages: List of chat messages with 'role' and 'content'
            **kwargs: Additional parameters (model, max_tokens, temperature, etc.)

        Returns:
            Generated chat response text
        """
        # Mock mode for testing without API key
        if self.mock_mode:
            return f"Mock chat response: {messages[-1].get('content', '')[:50]}..."

        model = kwargs.get("model", "gpt-3.5-turbo")
        max_tokens = kwargs.get("max_tokens", 1000)
        temperature = kwargs.get("temperature", 0.7)
        top_p = kwargs.get("top_p", 1.0)
        stop = kwargs.get("stop")

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
        }

        if stop:
            payload["stop"] = stop

        response = await self.client.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=self._get_headers(),
        )

        if response.status_code != 200:
            raise OpenAIError(
                f"OpenAI API error: {response.status_code} - {response.text}"
            )

        data = response.json()
        return data["choices"][0]["message"]["content"]

    async def stream(self, prompt: str, **kwargs: Any) -> AsyncGenerator[str, None]:
        """Generate a streaming text completion.

        Args:
            prompt: The prompt to complete
            **kwargs: Additional parameters

        Yields:
            Text chunks as they are generated
        """
        # Mock mode for testing without API key
        if self.mock_mode:
            for i, char in enumerate(f"Mock streaming response to: {prompt[:50]}..."):
                yield char
                import asyncio
                await asyncio.sleep(0.01)
            return

        model = kwargs.get("model", "gpt-3.5-turbo")
        max_tokens = kwargs.get("max_tokens", 1000)
        temperature = kwargs.get("temperature", 0.7)
        top_p = kwargs.get("top_p", 1.0)

        payload = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "stream": True,
        }

        async with self.client.stream(
            "POST",
            f"{self.base_url}/completions",
            json=payload,
            headers=self._get_headers(),
        ) as response:
            if response.status_code != 200:
                raise OpenAIError(
                    f"OpenAI API error: {response.status_code}"
                )

            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    import json
                    chunk = json.loads(data)
                    if "choices" in chunk and len(chunk["choices"]) > 0:
                        text = chunk["choices"][0].get("text", "")
                        if text:
                            yield text

    async def chat_stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncGenerator[str, None]:
        """Generate a streaming chat completion using OpenAI API.

        Args:
            messages: List of chat messages with 'role' and 'content'
            **kwargs: Additional parameters (model, max_tokens, temperature, etc.)

        Yields:
            Text chunks as they are generated
        """
        # Mock mode for testing without API key
        if self.mock_mode:
            response_text = f"Mock chat response: {messages[-1].get('content', '')[:50]}..."
            for i, char in enumerate(response_text):
                yield char
                import asyncio
                await asyncio.sleep(0.01)
            return

        import json

        model = kwargs.get("model", "gpt-3.5-turbo")
        max_tokens = kwargs.get("max_tokens", 1000)
        temperature = kwargs.get("temperature", 0.7)
        top_p = kwargs.get("top_p", 1.0)
        stop = kwargs.get("stop")

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "stream": True,
        }

        if stop:
            payload["stop"] = stop

        async with self.client.stream(
            "POST",
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=self._get_headers(),
        ) as response:
            if response.status_code != 200:
                raise OpenAIError(
                    f"OpenAI API error: {response.status_code} - {response.text}"
                )

            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        if "choices" in chunk and len(chunk["choices"]) > 0:
                            delta = chunk["choices"][0].get("delta", {})
                            text = delta.get("content", "")
                            if text:
                                yield text
                    except json.JSONDecodeError:
                        continue

    async def embed(
        self,
        input: str | list[str],
        model: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Generate embeddings using OpenAI API.

        Args:
            input: Text or list of texts to embed
            model: The embedding model to use
            **kwargs: Additional parameters (encoding_format, dimensions, etc.)

        Returns:
            Dict with embedding data
        """
        # Mock mode for testing without API key
        if self.mock_mode:
            texts = [input] if isinstance(input, str) else input
            mock_embeddings = []
            for _ in texts:
                # Return a mock embedding vector
                mock_embeddings.append([0.1] * 1536)
            return {
                "object": "list",
                "data": [
                    {"object": "embedding", "embedding": emb, "index": i}
                    for i, emb in enumerate(mock_embeddings)
                ],
                "model": model,
                "usage": {"prompt_tokens": sum(len(t.split()) for t in texts), "total_tokens": 0},
            }

        encoding_format = kwargs.get("encoding_format", "float")
        dimensions = kwargs.get("dimensions")

        payload: dict[str, Any] = {
            "model": model,
            "input": input,
            "encoding_format": encoding_format,
        }

        if dimensions:
            payload["dimensions"] = dimensions

        response = await self.client.post(
            f"{self.base_url}/embeddings",
            json=payload,
            headers=self._get_headers(),
        )

        if response.status_code != 200:
            raise OpenAIError(
                f"OpenAI API error: {response.status_code} - {response.text}"
            )

        return response.json()

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()

    async def __aenter__(self) -> "OpenAIProvider":
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        await self.close()


class OpenAIError(Exception):
    """Exception raised for OpenAI API errors."""

    pass