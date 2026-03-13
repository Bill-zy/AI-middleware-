"""Unit tests for request models."""

import pytest
from pydantic import ValidationError

from ai_middleware.models.request import (
    AIRequest,
    CompletionRequest,
    ChatRequest,
    ChatMessage,
    EmbeddingsRequest,
)


class TestAIRequest:
    """Tests for AIRequest base model."""

    def test_default_values(self):
        """Test default values are applied."""
        request = AIRequest()
        assert request.model == "gpt-4-turbo"
        assert request.provider is None

    def test_with_custom_values(self):
        """Test custom values are accepted."""
        request = AIRequest(model="claude-3", provider="anthropic")
        assert request.model == "claude-3"
        assert request.provider == "anthropic"

    def test_serialization(self):
        """Test serialization to dict."""
        request = AIRequest(model="gpt-4")
        data = request.model_dump()
        assert data["model"] == "gpt-4"


class TestChatMessage:
    """Tests for ChatMessage model."""

    def test_valid_message(self):
        """Test valid chat message."""
        message = ChatMessage(role="user", content="Hello")
        assert message.role == "user"
        assert message.content == "Hello"

    def test_missing_role(self):
        """Test that missing role raises error."""
        with pytest.raises(ValidationError):
            ChatMessage(content="Hello")

    def test_missing_content(self):
        """Test that missing content raises error."""
        with pytest.raises(ValidationError):
            ChatMessage(role="user")


class TestCompletionRequest:
    """Tests for CompletionRequest model."""

    def test_valid_request(self):
        """Test valid completion request."""
        request = CompletionRequest(prompt="Hello, world!")
        assert request.prompt == "Hello, world!"
        assert request.model == "gpt-4-turbo"

    def test_all_parameters(self):
        """Test all parameters are accepted."""
        request = CompletionRequest(
            prompt="Test prompt",
            model="gpt-4",
            max_tokens=2000,
            temperature=0.5,
            top_p=0.9,
            top_k=50,
            stream=True,
            presence_penalty=0.5,
            frequency_penalty=0.5,
        )
        assert request.prompt == "Test prompt"
        assert request.max_tokens == 2000
        assert request.temperature == 0.5
        assert request.top_p == 0.9
        assert request.top_k == 50
        assert request.stream is True

    def test_max_tokens_limits(self):
        """Test max_tokens validation."""
        # Valid values
        req = CompletionRequest(prompt="test", max_tokens=1)
        assert req.max_tokens == 1

        req = CompletionRequest(prompt="test", max_tokens=32000)
        assert req.max_tokens == 32000

        # Invalid - too low
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", max_tokens=0)

        # Invalid - too high
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", max_tokens=32001)

    def test_temperature_limits(self):
        """Test temperature validation."""
        # Valid values
        req = CompletionRequest(prompt="test", temperature=0.0)
        assert req.temperature == 0.0

        req = CompletionRequest(prompt="test", temperature=2.0)
        assert req.temperature == 2.0

        # Invalid - too low
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", temperature=-0.1)

        # Invalid - too high
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", temperature=2.1)

    def test_top_p_limits(self):
        """Test top_p validation."""
        # Valid values
        req = CompletionRequest(prompt="test", top_p=0.0)
        assert req.top_p == 0.0

        req = CompletionRequest(prompt="test", top_p=1.0)
        assert req.top_p == 1.0

        # Invalid - too low
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", top_p=-0.1)

        # Invalid - too high
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", top_p=1.1)

    def test_top_k_limits(self):
        """Test top_k validation."""
        # Valid values
        req = CompletionRequest(prompt="test", top_k=0)
        assert req.top_k == 0

        # Invalid - negative
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", top_k=-1)

    def test_stop_sequences(self):
        """Test stop sequences parameter."""
        request = CompletionRequest(
            prompt="Test",
            stop=["\n", "END"]
        )
        assert request.stop == ["\n", "END"]

    def test_logprobs_limits(self):
        """Test logprobs validation."""
        # Valid values
        req = CompletionRequest(prompt="test", logprobs=1)
        assert req.logprobs == 1

        req = CompletionRequest(prompt="test", logprobs=20)
        assert req.logprobs == 20

        # Invalid - too low
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", logprobs=0)

        # Invalid - too high
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", logprobs=21)

    def test_penalty_limits(self):
        """Test presence and frequency penalty limits."""
        # Valid values
        req = CompletionRequest(
            prompt="test",
            presence_penalty=-2.0,
            frequency_penalty=2.0
        )
        assert req.presence_penalty == -2.0
        assert req.frequency_penalty == 2.0

        # Invalid - too low
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", presence_penalty=-2.1)

        # Invalid - too high
        with pytest.raises(ValidationError):
            CompletionRequest(prompt="test", frequency_penalty=2.1)

    def test_streaming_default(self):
        """Test streaming defaults to False."""
        request = CompletionRequest(prompt="Test")
        assert request.stream is False


class TestChatRequest:
    """Tests for ChatRequest model."""

    def test_valid_request(self):
        """Test valid chat request."""
        request = ChatRequest(
            messages=[
                ChatMessage(role="system", content="You are a helpful assistant."),
                ChatMessage(role="user", content="Hello!"),
            ]
        )
        assert len(request.messages) == 2

    def test_empty_messages_raises_error(self):
        """Test that empty messages raises validation error."""
        with pytest.raises(ValidationError):
            ChatRequest(messages=[])

    def test_min_length_constraint(self):
        """Test min_length constraint on messages."""
        # One message should pass (min_length=1 means at least 1 message required)
        request = ChatRequest(messages=[ChatMessage(role="user", content="Hello")])
        assert len(request.messages) == 1

    def test_with_all_parameters(self):
        """Test chat request with all parameters."""
        request = ChatRequest(
            messages=[ChatMessage(role="user", content="Hello")],
            model="gpt-4",
            max_tokens=2000,
            temperature=0.5,
            top_p=0.9,
            top_k=50,
            stream=True,
            presence_penalty=0.5,
            frequency_penalty=0.5,
            seed=42,
        )
        assert request.max_tokens == 2000
        assert request.seed == 42
        assert request.stream is True

    def test_seed_optional(self):
        """Test that seed is optional."""
        request = ChatRequest(
            messages=[ChatMessage(role="user", content="Hello")]
        )
        assert request.seed is None


class TestEmbeddingsRequest:
    """Tests for EmbeddingsRequest model."""

    def test_valid_string_input(self):
        """Test embeddings request with string input."""
        request = EmbeddingsRequest(
            input="Hello, world!",
            model="text-embedding-ada-002"
        )
        assert request.input == "Hello, world!"
        assert request.model == "text-embedding-ada-002"

    def test_valid_list_input(self):
        """Test embeddings request with list input."""
        request = EmbeddingsRequest(
            input=["Hello", "World"],
            model="text-embedding-ada-002"
        )
        assert request.input == ["Hello", "World"]

    def test_missing_input_raises_error(self):
        """Test that missing input raises validation error."""
        with pytest.raises(ValidationError):
            EmbeddingsRequest(model="text-embedding-ada-002")

    def test_missing_model_raises_error(self):
        """Test that missing model raises validation error."""
        with pytest.raises(ValidationError):
            EmbeddingsRequest(input="Hello")

    def test_encoding_format_default(self):
        """Test encoding format defaults to float."""
        request = EmbeddingsRequest(
            input="test",
            model="text-embedding-ada-002"
        )
        assert request.encoding_format == "float"

    def test_dimensions_optional(self):
        """Test that dimensions is optional."""
        request = EmbeddingsRequest(
            input="test",
            model="text-embedding-ada-002"
        )
        assert request.dimensions is None

    def test_dimensions_limits(self):
        """Test dimensions validation."""
        # Valid values
        req = EmbeddingsRequest(input="test", model="test", dimensions=1)
        assert req.dimensions == 1

        req = EmbeddingsRequest(input="test", model="test", dimensions=3072)
        assert req.dimensions == 3072

        # Invalid - too low
        with pytest.raises(ValidationError):
            EmbeddingsRequest(input="test", model="test", dimensions=0)

        # Invalid - too high
        with pytest.raises(ValidationError):
            EmbeddingsRequest(input="test", model="test", dimensions=3073)

    def test_provider_optional(self):
        """Test that provider is optional."""
        request = EmbeddingsRequest(
            input="test",
            model="text-embedding-ada-002"
        )
        assert request.provider is None

    def test_with_provider(self):
        """Test embeddings request with provider."""
        request = EmbeddingsRequest(
            input="test",
            model="text-embedding-ada-002",
            provider="openai"
        )
        assert request.provider == "openai"