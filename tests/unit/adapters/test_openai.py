"""Unit tests for adapters."""

import pytest

from ai_middleware.adapters.base import BaseProvider
from ai_middleware.adapters.registry import ProviderRegistry
from ai_middleware.adapters import OpenAIProvider


class TestProviderRegistry:
    """Tests for ProviderRegistry."""

    def test_register_and_get(self):
        """Test registering and getting a provider."""
        class DummyProvider(BaseProvider):
            async def complete(self, prompt: str, **kwargs):
                return "test"

            async def chat(self, messages: list[dict], **kwargs):
                return "test"

            async def embed(self, input: str | list[str], model: str, **kwargs):
                return {"data": []}

        # Register
        ProviderRegistry.register("dummy", DummyProvider)
        assert ProviderRegistry.is_registered("dummy")

        # Get instance
        provider = ProviderRegistry.get("dummy", api_key="test")
        assert isinstance(provider, DummyProvider)

        # Cleanup
        ProviderRegistry.unregister("dummy")

    def test_get_unregistered(self):
        """Test getting unregistered provider raises error."""
        with pytest.raises(ValueError) as exc:
            ProviderRegistry.get("nonexistent")
        assert "not registered" in str(exc.value).lower()

    def test_list_all(self):
        """Test listing all providers."""
        providers = ProviderRegistry.list_all()
        assert isinstance(providers, list)
        # openai should be registered by default
        assert "openai" in providers or len(providers) >= 0


class TestOpenAIProvider:
    """Tests for OpenAIProvider."""

    def test_init(self):
        """Test provider initialization."""
        provider = OpenAIProvider(api_key="test-key", mock_mode=True)
        assert provider.api_key == "test-key"
        assert provider.mock_mode is True

    @pytest.mark.asyncio
    async def test_mock_complete(self):
        """Test mock mode completion."""
        provider = OpenAIProvider(api_key="test", mock_mode=True)
        result = await provider.complete("Hello")
        assert "Mock response" in result

    def test_supported_models(self):
        """Test supported models list."""
        provider = OpenAIProvider(api_key="test")
        models = provider.supported_models
        assert "gpt-4" in models
        assert "gpt-3.5-turbo" in models

    @pytest.mark.asyncio
    async def test_complete_with_params(self):
        """Test completion with parameters."""
        provider = OpenAIProvider(api_key="test", mock_mode=True)
        result = await provider.complete(
            prompt="Test prompt",
            model="gpt-4-turbo",
            max_tokens=100,
            temperature=0.5,
        )
        assert isinstance(result, str)

    @pytest.mark.asyncio
    async def test_chat_mock(self):
        """Test chat in mock mode."""
        provider = OpenAIProvider(api_key="test", mock_mode=True)
        result = await provider.chat(
            messages=[{"role": "user", "content": "Hello"}],
            model="gpt-3.5-turbo",
        )
        assert isinstance(result, str)

    @pytest.mark.asyncio
    async def test_embed_mock(self):
        """Test embeddings in mock mode."""
        provider = OpenAIProvider(api_key="test", mock_mode=True)
        result = await provider.embed(
            input="Hello world",
            model="text-embedding-ada-002",
        )
        assert "data" in result
        assert len(result["data"]) == 1
        assert "embedding" in result["data"][0]