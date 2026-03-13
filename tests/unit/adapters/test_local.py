"""Unit tests for Local Provider (Ollama)."""

import pytest

from ai_middleware.adapters.local import LocalProvider, LocalError


class TestLocalProvider:
    """Tests for LocalProvider."""

    def test_init(self):
        """Test provider initialization."""
        provider = LocalProvider(api_key="", mock_mode=True)
        assert provider.base_url == "http://localhost:11434"
        assert provider.mock_mode is True

    def test_init_with_custom_base_url(self):
        """Test initialization with custom base URL."""
        provider = LocalProvider(
            api_key="",
            base_url="http://192.168.1.100:8080",
            mock_mode=True,
        )
        assert provider.base_url == "http://192.168.1.100:8080"

    def test_supported_models(self):
        """Test supported models list."""
        provider = LocalProvider(api_key="", mock_mode=True)
        models = provider.supported_models
        assert "llama2" in models

    @pytest.mark.asyncio
    async def test_mock_complete(self):
        """Test mock mode completion."""
        provider = LocalProvider(api_key="", mock_mode=True)
        result = await provider.complete("Hello")
        assert "Mock response" in result

    @pytest.mark.asyncio
    async def test_complete_with_params(self):
        """Test completion with parameters."""
        provider = LocalProvider(api_key="", mock_mode=True)
        result = await provider.complete(
            prompt="Test prompt",
            model="llama2",
            max_tokens=100,
            temperature=0.5,
        )
        assert isinstance(result, str)

    @pytest.mark.asyncio
    async def test_mock_chat(self):
        """Test chat in mock mode."""
        provider = LocalProvider(api_key="", mock_mode=True)
        result = await provider.chat(
            messages=[{"role": "user", "content": "Hello"}],
            model="llama2",
        )
        assert isinstance(result, str)
        assert "Mock chat" in result

    @pytest.mark.asyncio
    async def test_embed_mock(self):
        """Test embeddings in mock mode."""
        provider = LocalProvider(api_key="", mock_mode=True)
        result = await provider.embed(
            input="Hello world",
            model="nomic-embed",
        )
        assert "data" in result
        assert isinstance(result["data"], list)

    @pytest.mark.asyncio
    async def test_stream_mock(self):
        """Test streaming in mock mode."""
        provider = LocalProvider(api_key="", mock_mode=True)
        chunks = []
        async for chunk in provider.stream("Hello"):
            chunks.append(chunk)
        assert len(chunks) > 0
        assert all(isinstance(c, str) for c in chunks)