"""Unit tests for base provider."""

import pytest
from typing import Any

from ai_middleware.adapters.base import BaseProvider


class ConcreteProvider(BaseProvider):
    """Concrete implementation of BaseProvider for testing."""

    async def complete(self, prompt: str, **kwargs: Any) -> str:
        return f"Completed: {prompt}"

    async def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        return f"Chat response for {len(messages)} messages"

    async def embed(
        self, input: str | list[str], model: str, **kwargs: Any
    ) -> dict[str, Any]:
        return {"embedding": [0.1, 0.2, 0.3]}


class TestBaseProvider:
    """Tests for BaseProvider class."""

    def test_class_attributes(self):
        """Test that class attributes are defined."""
        assert BaseProvider.BASE_URL == ""
        assert BaseProvider.SUPPORTED_MODELS == []

    def test_init_with_api_key(self):
        """Test initialization with API key."""
        provider = ConcreteProvider(api_key="test-key")
        assert provider.api_key == "test-key"
        assert provider.base_url == BaseProvider.BASE_URL

    def test_init_with_custom_base_url(self):
        """Test initialization with custom base URL."""
        provider = ConcreteProvider(
            api_key="test-key",
            base_url="https://custom.api/v1"
        )
        assert provider.base_url == "https://custom.api/v1"

    def test_init_defaults_to_class_base_url(self):
        """Test that base_url defaults to class attribute."""
        provider = ConcreteProvider(api_key="test-key")
        assert provider.base_url == BaseProvider.BASE_URL

    def test_supported_models_property(self):
        """Test supported_models property returns class attribute."""
        provider = ConcreteProvider(api_key="test-key")
        assert provider.supported_models == []

    def test_complete_is_abstract(self):
        """Test that complete is an abstract method."""
        # Trying to instantiate abstract class should fail
        with pytest.raises(TypeError):
            BaseProvider(api_key="test-key")

    def test_chat_is_abstract(self):
        """Test that chat is an abstract method."""
        # Trying to instantiate abstract class should fail
        with pytest.raises(TypeError):
            BaseProvider(api_key="test-key")

    def test_embed_is_abstract(self):
        """Test that embed is an abstract method."""
        # Trying to instantiate abstract class should fail
        with pytest.raises(TypeError):
            BaseProvider(api_key="test-key")

    @pytest.mark.asyncio
    async def test_stream_default_implementation(self):
        """Test that stream has a default implementation."""
        provider = ConcreteProvider(api_key="test-key")

        # The default stream yields the full response at once
        result = provider.stream("test prompt")
        chunks = [chunk async for chunk in result]
        assert len(chunks) == 1
        assert chunks[0] == "Completed: test prompt"

    @pytest.mark.asyncio
    async def test_complete_implementation(self):
        """Test complete method implementation."""
        provider = ConcreteProvider(api_key="test-key")
        result = await provider.complete("Hello world")
        assert result == "Completed: Hello world"

    @pytest.mark.asyncio
    async def test_chat_implementation(self):
        """Test chat method implementation."""
        provider = ConcreteProvider(api_key="test-key")
        messages = [
            {"role": "system", "content": "You are helpful."},
            {"role": "user", "content": "Hello!"},
        ]
        result = await provider.chat(messages)
        assert result == "Chat response for 2 messages"

    @pytest.mark.asyncio
    async def test_embed_implementation(self):
        """Test embed method implementation."""
        provider = ConcreteProvider(api_key="test-key")
        result = await provider.embed("Hello world", "text-embedding-ada-002")
        assert "embedding" in result
        assert result["embedding"] == [0.1, 0.2, 0.3]

    @pytest.mark.asyncio
    async def test_embed_with_list_input(self):
        """Test embed method with list input."""
        provider = ConcreteProvider(api_key="test-key")
        result = await provider.embed(
            ["Hello", "World"],
            "text-embedding-ada-002"
        )
        assert "embedding" in result

    @pytest.mark.asyncio
    async def test_stream_with_kwargs(self):
        """Test stream passes kwargs to complete."""
        provider = ConcreteProvider(api_key="test-key")
        result = provider.stream("test", max_tokens=100)
        chunks = [chunk async for chunk in result]
        # Default implementation just yields complete result
        assert len(chunks) >= 1


class TestBaseProviderInheritance:
    """Tests for BaseProvider inheritance behavior."""

    def test_must_implement_complete(self):
        """Test that incomplete implementations fail."""
        class IncompleteProvider(BaseProvider):
            async def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
                pass

            async def embed(self, input: str | list[str], model: str, **kwargs: Any) -> dict[str, Any]:
                pass

        with pytest.raises(TypeError):
            IncompleteProvider(api_key="test")

    def test_must_implement_chat(self):
        """Test that incomplete implementations fail."""
        class IncompleteProvider(BaseProvider):
            async def complete(self, prompt: str, **kwargs: Any) -> str:
                pass

            async def embed(self, input: str | list[str], model: str, **kwargs: Any) -> dict[str, Any]:
                pass

        with pytest.raises(TypeError):
            IncompleteProvider(api_key="test")

    def test_must_implement_embed(self):
        """Test that incomplete implementations fail."""
        class IncompleteProvider(BaseProvider):
            async def complete(self, prompt: str, **kwargs: Any) -> str:
                pass

            async def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
                pass

        with pytest.raises(TypeError):
            IncompleteProvider(api_key="test")