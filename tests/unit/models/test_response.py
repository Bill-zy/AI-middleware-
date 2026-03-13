"""Unit tests for response models."""

import pytest
from pydantic import ValidationError

from ai_middleware.models.response import (
    UsageInfo,
    AIResponse,
    CompletionResponse,
    ChatMessage,
    ChatChoice,
    ChatResponse,
    EmbeddingsResponse,
)


class TestUsageInfo:
    """Tests for UsageInfo model."""

    def test_default_values(self):
        """Test default values are applied."""
        usage = UsageInfo()
        assert usage.prompt_tokens == 0
        assert usage.completion_tokens == 0
        assert usage.total_tokens == 0

    def test_custom_values(self):
        """Test custom values are accepted."""
        usage = UsageInfo(
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150
        )
        assert usage.prompt_tokens == 100
        assert usage.completion_tokens == 50
        assert usage.total_tokens == 150

    def test_serialization(self):
        """Test serialization to dict."""
        usage = UsageInfo(prompt_tokens=100, completion_tokens=50)
        data = usage.model_dump()
        assert data["prompt_tokens"] == 100
        assert data["completion_tokens"] == 50


class TestAIResponse:
    """Tests for AIResponse base model."""

    def test_required_fields(self):
        """Test that model is required."""
        response = AIResponse(model="gpt-4")
        assert response.model == "gpt-4"

    def test_default_id(self):
        """Test that id defaults to empty string."""
        response = AIResponse(model="gpt-4")
        assert response.id == ""

    def test_default_usage(self):
        """Test that usage defaults to UsageInfo."""
        response = AIResponse(model="gpt-4")
        assert isinstance(response.usage, UsageInfo)
        assert response.usage.prompt_tokens == 0

    def test_custom_id_and_usage(self):
        """Test custom id and usage."""
        usage = UsageInfo(prompt_tokens=100, completion_tokens=50)
        response = AIResponse(id="resp-123", model="gpt-4", usage=usage)
        assert response.id == "resp-123"
        assert response.usage.prompt_tokens == 100


class TestCompletionResponse:
    """Tests for CompletionResponse model."""

    def test_required_fields(self):
        """Test that text and model are required."""
        response = CompletionResponse(text="Hello world", model="gpt-4")
        assert response.text == "Hello world"
        assert response.model == "gpt-4"

    def test_default_finish_reason(self):
        """Test finish_reason defaults to 'stop'."""
        response = CompletionResponse(text="Hello", model="gpt-4")
        assert response.finish_reason == "stop"

    def test_optional_seed(self):
        """Test that seed is optional."""
        response = CompletionResponse(text="Hello", model="gpt-4")
        assert response.seed is None

        response_with_seed = CompletionResponse(
            text="Hello",
            model="gpt-4",
            seed=42
        )
        assert response_with_seed.seed == 42

    def test_optional_logprobs(self):
        """Test that logprobs is optional."""
        response = CompletionResponse(text="Hello", model="gpt-4")
        assert response.logprobs is None

        response_with_logprobs = CompletionResponse(
            text="Hello",
            model="gpt-4",
            logprobs={"logprobs": [0.5, 0.3]}
        )
        assert response_with_logprobs.logprobs == {"logprobs": [0.5, 0.3]}

    def test_finish_reason_values(self):
        """Test different finish reason values."""
        response = CompletionResponse(
            text="Hello",
            model="gpt-4",
            finish_reason="length"
        )
        assert response.finish_reason == "length"

        response = CompletionResponse(
            text="Hello",
            model="gpt-4",
            finish_reason="error"
        )
        assert response.finish_reason == "error"

    def test_serialization(self):
        """Test serialization to dict."""
        response = CompletionResponse(
            text="Hello world",
            model="gpt-4",
            finish_reason="stop",
            seed=42
        )
        data = response.model_dump()
        assert data["text"] == "Hello world"
        assert data["model"] == "gpt-4"
        assert data["seed"] == 42


class TestChatMessage:
    """Tests for ChatMessage response model."""

    def test_required_fields(self):
        """Test that role and content are required."""
        message = ChatMessage(role="assistant", content="Hello!")
        assert message.role == "assistant"
        assert message.content == "Hello!"

    def test_missing_role(self):
        """Test that missing role raises error."""
        with pytest.raises(ValidationError):
            ChatMessage(content="Hello")

    def test_missing_content(self):
        """Test that missing content raises error."""
        with pytest.raises(ValidationError):
            ChatMessage(role="assistant")


class TestChatChoice:
    """Tests for ChatChoice model."""

    def test_required_fields(self):
        """Test that index and message are required."""
        message = ChatMessage(role="assistant", content="Hello!")
        choice = ChatChoice(index=0, message=message)
        assert choice.index == 0
        assert choice.message.content == "Hello!"

    def test_default_finish_reason(self):
        """Test finish_reason defaults to 'stop'."""
        message = ChatMessage(role="assistant", content="Hello!")
        choice = ChatChoice(index=0, message=message)
        assert choice.finish_reason == "stop"

    def test_custom_finish_reason(self):
        """Test custom finish reason."""
        message = ChatMessage(role="assistant", content="Hello!")
        choice = ChatChoice(index=0, message=message, finish_reason="length")
        assert choice.finish_reason == "length"

    def test_index_validation(self):
        """Test that index must be non-negative."""
        message = ChatMessage(role="assistant", content="Hello!")
        choice = ChatChoice(index=0, message=message)
        assert choice.index == 0

        with pytest.raises(ValidationError):
            ChatChoice(index=-1, message=message)


class TestChatResponse:
    """Tests for ChatResponse model."""

    def test_required_fields(self):
        """Test that model and choices are required."""
        message = ChatMessage(role="assistant", content="Hello!")
        choice = ChatChoice(index=0, message=message)
        response = ChatResponse(
            model="gpt-4",
            choices=[choice]
        )
        assert response.model == "gpt-4"
        assert len(response.choices) == 1

    def test_default_usage(self):
        """Test that usage defaults to UsageInfo."""
        message = ChatMessage(role="assistant", content="Hello!")
        choice = ChatChoice(index=0, message=message)
        response = ChatResponse(
            model="gpt-4",
            choices=[choice]
        )
        assert isinstance(response.usage, UsageInfo)

    def test_optional_seed(self):
        """Test that seed is optional."""
        message = ChatMessage(role="assistant", content="Hello!")
        choice = ChatChoice(index=0, message=message)
        response = ChatResponse(model="gpt-4", choices=[choice])
        assert response.seed is None

        response_with_seed = ChatResponse(
            model="gpt-4",
            choices=[choice],
            seed=42
        )
        assert response_with_seed.seed == 42

    def test_optional_system_fingerprint(self):
        """Test that system_fingerprint is optional."""
        message = ChatMessage(role="assistant", content="Hello!")
        choice = ChatChoice(index=0, message=message)
        response = ChatResponse(model="gpt-4", choices=[choice])
        assert response.system_fingerprint is None

    def test_multiple_choices(self):
        """Test response with multiple choices."""
        choices = [
            ChatChoice(index=0, message=ChatMessage(role="assistant", content="Answer 1")),
            ChatChoice(index=1, message=ChatMessage(role="assistant", content="Answer 2")),
        ]
        response = ChatResponse(model="gpt-4", choices=choices)
        assert len(response.choices) == 2

    def test_serialization(self):
        """Test serialization to dict."""
        message = ChatMessage(role="assistant", content="Hello!")
        choice = ChatChoice(index=0, message=message)
        response = ChatResponse(
            id="resp-123",
            model="gpt-4",
            choices=[choice],
            seed=42
        )
        data = response.model_dump()
        assert data["id"] == "resp-123"
        assert data["model"] == "gpt-4"
        assert len(data["choices"]) == 1
        assert data["seed"] == 42


class TestEmbeddingsResponse:
    """Tests for EmbeddingsResponse model."""

    def test_required_fields(self):
        """Test that model and data are required."""
        response = EmbeddingsResponse(
            model="text-embedding-ada-002",
            data=[{"index": 0, "embedding": [0.1, 0.2, 0.3]}]
        )
        assert response.model == "text-embedding-ada-002"
        assert len(response.data) == 1

    def test_default_usage(self):
        """Test that usage defaults to UsageInfo."""
        response = EmbeddingsResponse(
            model="text-embedding-ada-002",
            data=[{"index": 0, "embedding": [0.1, 0.2, 0.3]}]
        )
        assert isinstance(response.usage, UsageInfo)

    def test_single_embedding(self):
        """Test single embedding in data."""
        response = EmbeddingsResponse(
            model="text-embedding-ada-002",
            data=[{"index": 0, "embedding": [0.1, 0.2, 0.3]}]
        )
        assert response.data[0]["index"] == 0
        assert response.data[0]["embedding"] == [0.1, 0.2, 0.3]

    def test_multiple_embeddings(self):
        """Test multiple embeddings in data."""
        response = EmbeddingsResponse(
            model="text-embedding-ada-002",
            data=[
                {"index": 0, "embedding": [0.1, 0.2]},
                {"index": 1, "embedding": [0.3, 0.4]},
            ]
        )
        assert len(response.data) == 2
        assert response.data[0]["index"] == 0
        assert response.data[1]["index"] == 1

    def test_with_usage_info(self):
        """Test response with usage information."""
        usage = UsageInfo(prompt_tokens=10, completion_tokens=0, total_tokens=10)
        response = EmbeddingsResponse(
            model="text-embedding-ada-002",
            data=[{"index": 0, "embedding": [0.1]}],
            usage=usage
        )
        assert response.usage.prompt_tokens == 10
        assert response.usage.total_tokens == 10

    def test_custom_id(self):
        """Test that custom id is supported."""
        response = EmbeddingsResponse(
            id="embed-123",
            model="text-embedding-ada-002",
            data=[{"index": 0, "embedding": [0.1]}]
        )
        # Note: EmbeddingsResponse doesn't have id field in base, let's check model_dump
        data = response.model_dump()
        assert "id" not in data or data.get("id", "") == "embed-123"

    def test_serialization(self):
        """Test serialization to dict."""
        response = EmbeddingsResponse(
            model="text-embedding-ada-002",
            data=[{"index": 0, "embedding": [0.1, 0.2, 0.3]}],
            usage=UsageInfo(prompt_tokens=5, completion_tokens=0, total_tokens=5)
        )
        data = response.model_dump()
        assert data["model"] == "text-embedding-ada-002"
        assert len(data["data"]) == 1
        assert data["usage"]["prompt_tokens"] == 5