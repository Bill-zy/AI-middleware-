"""Unit tests for validator middleware."""

import pytest
from fastapi import HTTPException

from ai_middleware.middleware.validator import (
    validate_completion_request,
    validate_chat_request,
    validate_embeddings_request,
    validate_model_name,
    validate_api_key,
)


class TestValidateCompletionRequest:
    """Tests for validate_completion_request."""

    def test_valid_request(self):
        """Test valid completion request."""
        data = {
            "prompt": "Hello, world!",
            "model": "gpt-4-turbo",
        }
        result = validate_completion_request(data)
        assert result.prompt == "Hello, world!"
        assert result.model == "gpt-4-turbo"

    def test_default_values(self):
        """Test default values are applied."""
        data = {"prompt": "Test"}
        result = validate_completion_request(data)
        assert result.max_tokens == 1000
        assert result.temperature == 0.7

    def test_invalid_request(self):
        """Test invalid request raises HTTPException."""
        data = {"model": "gpt-4"}
        with pytest.raises(HTTPException) as exc:
            validate_completion_request(data)
        assert exc.value.status_code == 422


class TestValidateChatRequest:
    """Tests for validate_chat_request."""

    def test_valid_request(self):
        """Test valid chat request."""
        data = {
            "messages": [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Hello!"},
            ],
            "model": "gpt-4-turbo",
        }
        result = validate_chat_request(data)
        assert len(result.messages) == 2

    def test_empty_messages(self):
        """Test empty messages raises error."""
        data = {"messages": [], "model": "gpt-4-turbo"}
        with pytest.raises(HTTPException) as exc:
            validate_chat_request(data)
        assert exc.value.status_code == 422


class TestValidateEmbeddingsRequest:
    """Tests for validate_embeddings_request."""

    def test_valid_string_input(self):
        """Test valid embeddings request with string input."""
        data = {
            "input": "Hello, world!",
            "model": "text-embedding-ada-002",
        }
        result = validate_embeddings_request(data)
        assert result.input == "Hello, world!"

    def test_valid_list_input(self):
        """Test valid embeddings request with list input."""
        data = {
            "input": ["Hello", "World"],
            "model": "text-embedding-ada-002",
        }
        result = validate_embeddings_request(data)
        assert result.input == ["Hello", "World"]


class TestValidateModelName:
    """Tests for validate_model_name."""

    def test_valid_model(self):
        """Test valid model name."""
        assert validate_model_name("gpt-4-turbo") is True

    def test_empty_model(self):
        """Test empty model name raises error."""
        with pytest.raises(HTTPException) as exc:
            validate_model_name("")
        assert exc.value.status_code == 422

    def test_whitespace_only_model(self):
        """Test whitespace-only model name raises error."""
        with pytest.raises(HTTPException) as exc:
            validate_model_name("   ")
        assert exc.value.status_code == 422

    def test_restricted_models(self):
        """Test model restriction."""
        allowed = ["gpt-4-turbo", "gpt-3.5-turbo"]
        with pytest.raises(HTTPException) as exc:
            validate_model_name("gpt-4", allowed_models=allowed)
        assert exc.value.status_code == 400


class TestValidateApiKey:
    """Tests for validate_api_key."""

    def test_valid_key(self):
        """Test valid API key."""
        assert validate_api_key("sk-test-key-12345") is True

    def test_required_key_missing(self):
        """Test missing required key raises error."""
        with pytest.raises(HTTPException) as exc:
            validate_api_key(None, required=True)
        assert exc.value.status_code == 401

    def test_optional_key_missing(self):
        """Test missing optional key is allowed."""
        assert validate_api_key(None, required=False) is True

    def test_empty_key(self):
        """Test empty key raises error."""
        with pytest.raises(HTTPException) as exc:
            validate_api_key("")
        assert exc.value.status_code == 401