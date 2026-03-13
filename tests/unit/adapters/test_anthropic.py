"""Unit tests for Anthropic Provider."""

import pytest

from ai_middleware.adapters.anthropic import AnthropicProvider, AnthropicError


class TestAnthropicProvider:
    """Tests for AnthropicProvider."""

    def test_init(self):
        """Test provider initialization."""
        provider = AnthropicProvider(api_key="test-key", mock_mode=True)
        assert provider.api_key == "test-key"
        assert provider.mock_mode is True

    def test_init_with_custom_base_url(self):
        """Test initialization with custom base URL."""
        provider = AnthropicProvider(
            api_key="test-key",
            base_url="https://custom.anthropic.com/v1",
            mock_mode=True,
        )
        assert provider.base_url == "https://custom.anthropic.com/v1"

    def test_supported_models(self):
        """Test supported models list."""
        provider = AnthropicProvider(api_key="test", mock_mode=True)
        models = provider.supported_models
        assert "claude-3-5" in models
        assert "claude-3" in models
        assert "claude-2" in models

    @pytest.mark.asyncio
    async def test_mock_complete(self):
        """Test mock mode completion."""
        provider = AnthropicProvider(api_key="test", mock_mode=True)
        result = await provider.complete("Hello")
        assert "Mock response" in result

    @pytest.mark.asyncio
    async def test_complete_with_params(self):
        """Test completion with parameters."""
        provider = AnthropicProvider(api_key="test", mock_mode=True)
        result = await provider.complete(
            prompt="Test prompt",
            model="claude-3-5",
            max_tokens=100,
            temperature=0.5,
        )
        assert isinstance(result, str)

    @pytest.mark.asyncio
    async def test_mock_chat(self):
        """Test chat in mock mode."""
        provider = AnthropicProvider(api_key="test", mock_mode=True)
        result = await provider.chat(
            messages=[{"role": "user", "content": "Hello"}],
            model="claude-3",
        )
        assert isinstance(result, str)
        assert "Mock chat" in result

    @pytest.mark.asyncio
    async def test_embed_mock(self):
        """Test embeddings in mock mode."""
        provider = AnthropicProvider(api_key="test", mock_mode=True)
        result = await provider.embed(
            input="Hello world",
            model="claude-embed-multilingual-v1",
        )
        assert "data" in result
        assert isinstance(result["data"], list)

    @pytest.mark.asyncio
    async def test_stream_mock(self):
        """Test streaming in mock mode."""
        provider = AnthropicProvider(api_key="test", mock_mode=True)
        chunks = []
        async for chunk in provider.stream("Hello"):
            chunks.append(chunk)
        assert len(chunks) > 0
        assert all(isinstance(c, str) for c in chunks)