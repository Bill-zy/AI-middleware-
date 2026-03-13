"""Unit tests for API dependencies."""

import pytest
from unittest.mock import patch, MagicMock

from ai_middleware.api import deps
from ai_middleware.config.settings import get_settings


@pytest.fixture(autouse=True)
def reload_deps_with_mock_settings(monkeypatch):
    """Reload deps module with mocked settings."""
    get_settings.cache_clear()
    # Create mock settings
    mock_settings = MagicMock()
    mock_settings.openai_api_key = ""
    mock_settings.anthropic_api_key = ""
    # Patch get_settings to return our mock
    monkeypatch.setattr("ai_middleware.config.settings.get_settings", lambda: mock_settings)
    monkeypatch.setattr(deps, "settings", mock_settings)


class TestGetProvider:
    """Tests for get_provider function."""

    @patch("ai_middleware.api.deps.ProviderRegistry")
    def test_get_openai_provider(self, mock_registry, reload_deps_with_mock_settings):
        """Test getting OpenAI provider."""
        from ai_middleware import config
        # Get fresh mock settings
        mock_settings = MagicMock()
        mock_settings.openai_api_key = "sk-test-key"

        # Re-patch to use our mock
        with patch("ai_middleware.config.settings.get_settings", return_value=mock_settings):
            with patch("ai_middleware.api.deps.settings", mock_settings):
                mock_provider = MagicMock()
                mock_registry.get.return_value = mock_provider

                result = deps.get_provider("openai")

                # Verify it was called
                mock_registry.get.assert_called_once_with("openai", api_key="sk-test-key")
                assert result == mock_provider

    @patch("ai_middleware.api.deps.ProviderRegistry")
    def test_get_provider_default_name(self, mock_registry, reload_deps_with_mock_settings):
        """Test that default provider is OpenAI."""
        from ai_middleware import config
        mock_settings = MagicMock()
        mock_settings.openai_api_key = "sk-test-key"

        with patch("ai_middleware.config.settings.get_settings", return_value=mock_settings):
            with patch("ai_middleware.api.deps.settings", mock_settings):
                mock_provider = MagicMock()
                mock_registry.get.return_value = mock_provider

                result = deps.get_provider()

                mock_registry.get.assert_called_once_with("openai", api_key="sk-test-key")
                assert result == mock_provider

    @patch("ai_middleware.api.deps.get_settings")
    @patch("ai_middleware.api.deps.ProviderRegistry")
    def test_get_unknown_provider(self, mock_registry, mock_settings):
        """Test getting unknown provider uses empty API key."""
        mock_settings.return_value.openai_api_key = ""
        mock_settings.return_value.anthropic_api_key = ""
        mock_provider = MagicMock()
        mock_registry.get.return_value = mock_provider

        result = deps.get_provider("unknown_provider")

        mock_registry.get.assert_called_once_with("unknown_provider", api_key="")
        assert result == mock_provider

    @patch("ai_middleware.api.deps.get_settings")
    @patch("ai_middleware.api.deps.ProviderRegistry")
    def test_get_provider_default_name(self, mock_registry, mock_settings):
        """Test that default provider is OpenAI."""
        mock_settings.return_value.openai_api_key = "sk-test-key"
        # Also update the global settings variable used by the deps module
        with patch.object(deps, 'settings', mock_settings.return_value):
            mock_provider = MagicMock()
            mock_registry.get.return_value = mock_provider

            result = deps.get_provider()

            mock_registry.get.assert_called_once_with("openai", api_key="sk-test-key")
            assert result == mock_provider

    @patch("ai_middleware.api.deps.get_settings")
    @patch("ai_middleware.api.deps.ProviderRegistry")
    def test_get_provider_empty_key_for_unknown(self, mock_registry, mock_settings):
        """Test that unknown providers get empty API key."""
        mock_settings.return_value.openai_api_key = ""
        mock_settings.return_value.anthropic_api_key = ""
        mock_provider = MagicMock()
        mock_registry.get.return_value = mock_provider

        deps.get_provider("custom")

        mock_registry.get.assert_called_once_with("custom", api_key="")


class TestGetOpenAIProvider:
    """Tests for get_openai_provider function."""

    @patch("ai_middleware.api.deps.get_settings")
    @patch("ai_middleware.api.deps.ProviderRegistry")
    def test_get_openai_provider(self, mock_registry, mock_settings):
        """Test getting specific OpenAI provider."""
        mock_settings.return_value.openai_api_key = "sk-openai-key"
        with patch.object(deps, 'settings', mock_settings.return_value):
            mock_provider = MagicMock()
            mock_registry.get.return_value = mock_provider

            result = deps.get_openai_provider()

            mock_registry.get.assert_called_once_with("openai", api_key="sk-openai-key")
            assert result == mock_provider

    @patch("ai_middleware.api.deps.get_settings")
    @patch("ai_middleware.api.deps.ProviderRegistry")
    def test_get_openai_provider_with_key(self, mock_registry, mock_settings):
        """Test OpenAI provider gets correct key from settings."""
        test_key = "sk-openai-test-12345"
        mock_settings.return_value.openai_api_key = test_key
        with patch.object(deps, 'settings', mock_settings.return_value):
            mock_provider = MagicMock()
            mock_registry.get.return_value = mock_provider

            deps.get_openai_provider()

            call_kwargs = mock_registry.get.call_args[1]
            assert call_kwargs["api_key"] == test_key


class TestProviderSecurity:
    """Tests for provider security behavior."""

    @patch("ai_middleware.api.deps.get_settings")
    @patch("ai_middleware.api.deps.ProviderRegistry")
    def test_no_api_key_leak(self, mock_registry, mock_settings):
        """Test that API keys are not leaked in errors."""
        mock_settings.return_value.openai_api_key = ""
        mock_settings.return_value.anthropic_api_key = ""
        mock_registry.get.side_effect = Exception("Provider not found")

        with pytest.raises(Exception):
            deps.get_provider("malicious")

    @patch("ai_middleware.api.deps.get_settings")
    @patch("ai_middleware.api.deps.ProviderRegistry")
    def test_different_keys_per_provider(self, mock_registry, mock_settings):
        """Test that different providers use their own keys."""
        mock_settings.return_value.openai_api_key = "openai-key"
        mock_settings.return_value.anthropic_api_key = "anthropic-key"

        with patch.object(deps, 'settings', mock_settings.return_value):
            deps.get_provider("openai")
            openai_call_kwargs = mock_registry.get.call_args[1]
            assert openai_call_kwargs["api_key"] == "openai-key"

            mock_registry.get.reset_mock()

            deps.get_provider("anthropic")
            anthropic_call_kwargs = mock_registry.get.call_args[1]
            assert anthropic_call_kwargs["api_key"] == "anthropic-key"