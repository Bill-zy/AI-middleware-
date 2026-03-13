"""Local provider (Ollama) implementation for AI Middleware."""

from typing import Any, AsyncGenerator

import httpx

from .base import BaseProvider


class LocalError(Exception):
    """Exception raised for Local/Ollama API errors."""

    pass


class LocalProvider(BaseProvider):
    """Local/Ollama API provider implementation."""

    BASE_URL = "http://localhost:11434"

    SUPPORTED_MODELS = [
        "llama2",
        "mistral",
        "codellama",
        "nomicllm",
    ]

    def __init__(self, api_key: str = "", base_url: str = "", mock_mode: bool = False):
        """Initialize Local/Ollama provider.

        Args:
            api_key: Not required for local (kept for interface compatibility)
            base_url: Optional custom base URL (defaults to localhost:11434)
            mock_mode: If True, return mock responses for testing
        """
        super().__init__(api_key, base_url or self.BASE_URL)
        self.mock_mode = mock_mode
        self.client = httpx.AsyncClient(
            timeout=120.0,
            follow_redirects=True,
        )

    def _get_headers(self) -> dict[str, str]:
        """Get request headers."""
        return {
            "Content-Type": "application/json",
        }

    async def complete(self, prompt: str, **kwargs: Any) -> str:
        """Generate a text completion using Ollama API.

        Args:
            prompt: The prompt to complete
            **kwargs: Additional parameters (model, max_tokens, temperature, etc.)

        Returns:
            Generated text completion
        """
        if self.mock_mode:
            return f"Mock response to: {prompt[:50]}..."

        model = kwargs.get("model", "llama2")
        max_tokens = kwargs.get("max_tokens", 256)
        temperature = kwargs.get("temperature", 0.7)
        stream = kwargs.get("stream", False)

        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": stream,
        }

        response = await self.client.post(
            f"{self.base_url}/api/generate",
            json=payload,
            headers=self._get_headers(),
        )

        if response.status_code != 200:
            raise LocalError(
                f"Local API error: {response.status_code} - {response.text}"
            )

        data = response.json()
        return data.get("response", "")

    async def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Generate a chat completion using Ollama API.

        Args:
            messages: List of chat messages with 'role' and 'content'
            **kwargs: Additional parameters (model, max_tokens, temperature, etc.)

        Returns:
            Generated chat response text
        """
        if self.mock_mode:
            last_msg = messages[-1].get("content", "") if messages else ""
            return f"Mock chat response: {last_msg[:50]}..."

        model = kwargs.get("model", "llama2")
        max_tokens = kwargs.get("max_tokens", 256)
        temperature = kwargs.get("temperature", 0.7)

        # Convert chat messages to simple prompt format
        prompt = "\n".join(
            f"{msg['role'].capitalize()}: {msg['content']}"
            for msg in messages
        )
        prompt += "\nAssistant:"

        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }

        response = await self.client.post(
            f"{self.base_url}/api/generate",
            json=payload,
            headers=self._get_headers(),
        )

        if response.status_code != 200:
            raise LocalError(
                f"Local API error: {response.status_code} - {response.text}"
            )

        data = response.json()
        return data.get("response", "")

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

        model = kwargs.get("model", "llama2")
        max_tokens = kwargs.get("max_tokens", 256)
        temperature = kwargs.get("temperature", 0.7)

        payload = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }

        async with self.client.stream(
            "POST",
            f"{self.base_url}/api/generate",
            json=payload,
            headers=self._get_headers(),
        ) as response:
            if response.status_code != 200:
                raise LocalError(
                    f"Local API error: {response.status_code}"
                )

            async for line in response.aiter_lines():
                if line:
                    try:
                        import json
                        chunk = json.loads(line)
                        if "response" in chunk:
                            yield chunk["response"]
                        if chunk.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue

    async def chat_stream(self, messages: list[dict[str, str]], **kwargs: Any) -> AsyncGenerator[str, None]:
        """Generate a streaming chat completion using Ollama API.

        Args:
            messages: List of chat messages with 'role' and 'content'
            **kwargs: Additional parameters (model, max_tokens, temperature, etc.)

        Yields:
            Text chunks as they are generated
        """
        import json

        if self.mock_mode:
            last_msg = messages[-1].get("content", "") if messages else ""
            for char in f"Mock chat response: {last_msg[:50]}...":
                yield char
                import asyncio
                await asyncio.sleep(0.01)
            return

        model = kwargs.get("model", "llama2")
        max_tokens = kwargs.get("max_tokens", 256)
        temperature = kwargs.get("temperature", 0.7)

        # Convert chat messages to simple prompt format
        prompt = "\n".join(
            f"{msg['role'].capitalize()}: {msg['content']}"
            for msg in messages
        )
        prompt += "\nAssistant:"

        payload = {
            "model": model,
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }

        async with self.client.stream(
            "POST",
            f"{self.base_url}/api/generate",
            json=payload,
            headers=self._get_headers(),
        ) as response:
            if response.status_code != 200:
                raise LocalError(
                    f"Local API error: {response.status_code} - {response.text}"
                )

            async for line in response.aiter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        if "response" in chunk:
                            yield chunk["response"]
                        if chunk.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue

    async def embed(
        self,
        input: str | list[str],
        model: str,
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Generate embeddings using Ollama API.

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
                mock_embeddings.append([0.1] * 768)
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
            "input": texts,
        }

        response = await self.client.post(
            f"{self.base_url}/api/embed",
            json=payload,
            headers=self._get_headers(),
        )

        if response.status_code != 200:
            raise LocalError(
                f"Local API error: {response.status_code} - {response.text}"
            )

        return response.json()

    async def close(self) -> None:
        """Close the HTTP client."""
        await self.client.aclose()

    async def __aenter__(self) -> "LocalProvider":
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        await self.close()