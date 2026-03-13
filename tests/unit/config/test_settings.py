"""Unit tests for settings module."""

import os
import pytest
from unittest.mock import patch, MagicMock

from ai_middleware.config.settings import Settings, get_settings


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """Clean environment variables for settings tests."""
    # Remove relevant env vars that might affect settings
    env_vars = [
        "HOST", "PORT", "DEBUG", "WORKERS",
        "OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_DEFAULT_MODEL",
        "ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "ANTHROPIC_DEFAULT_MODEL",
        "MOCK_MODE"
    ]
    for var in env_vars:
        monkeypatch.delenv(var, raising=False)
    # Ensure Settings doesn't load .env file during tests
    # Use an invalid env_file path
    Settings.model_config = {**Settings.model_config, "env_file": None}


class TestSettings:
    """Tests for Settings class."""

    def test_default_values(self, clean_env):
        """Test that default values are applied correctly."""
        settings = Settings()
        assert settings.host == "0.0.0.0"
        assert settings.port == 8000
        assert settings.debug is False
        assert settings.workers == 1

    def test_openai_defaults(self, clean_env):
        """Test OpenAI configuration defaults."""
        settings = Settings()
        assert settings.openai_api_key == ""
        assert settings.openai_base_url == "https://api.openai.com/v1"
        assert settings.openai_default_model == "gpt-4-turbo"

    def test_anthropic_defaults(self, clean_env):
        """Test Anthropic configuration defaults."""
        settings = Settings()
        assert settings.anthropic_api_key == ""
        assert settings.anthropic_base_url == "https://api.anthropic.com/v1"
        assert settings.anthropic_default_model == "claude-3"

    def test_local_defaults(self):
        """Test local provider configuration defaults."""
        settings = Settings()
        assert settings.local_provider_url == "http://localhost:11434"
        assert settings.local_base_url == "http://localhost:11434"
        assert settings.local_default_model == "llama2"

    def test_redis_defaults(self):
        """Test Redis configuration defaults."""
        settings = Settings()
        assert settings.redis_host == "localhost"
        assert settings.redis_port == 6379
        assert settings.redis_db == 0
        assert settings.redis_password == ""

    def test_jwt_defaults(self):
        """Test JWT configuration defaults."""
        settings = Settings()
        assert settings.jwt_secret_key == "your-secret-key-change-in-production"
        assert settings.jwt_algorithm == "HS256"
        assert settings.jwt_access_token_expire_minutes == 30

    def test_rate_limit_defaults(self):
        """Test rate limiting defaults."""
        settings = Settings()
        assert settings.rate_limit_enabled is True
        assert settings.rate_limit_per_minute == 60

    def test_logging_defaults(self):
        """Test logging configuration defaults."""
        settings = Settings()
        assert settings.log_level == "INFO"
        assert settings.log_file_path == "./logs/ai-middleware.log"

    def test_cors_defaults(self):
        """Test CORS configuration defaults."""
        settings = Settings()
        assert settings.cors_origins == "http://localhost:3000,http://localhost:8080"

    def test_testing_defaults(self, clean_env):
        """Test testing configuration defaults."""
        settings = Settings()
        assert settings.mock_mode is False


class TestCorsOriginsList:
    """Tests for cors_origins_list property."""

    def test_single_origin(self):
        """Test parsing single origin."""
        settings = Settings(cors_origins="http://localhost:3000")
        result = settings.cors_origins_list
        assert result == ["http://localhost:3000"]

    def test_multiple_origins(self):
        """Test parsing multiple origins."""
        settings = Settings(cors_origins="http://localhost:3000,http://localhost:8080")
        result = settings.cors_origins_list
        assert result == ["http://localhost:3000", "http://localhost:8080"]

    def test_multiple_origins_with_spaces(self):
        """Test parsing origins with spaces."""
        settings = Settings(cors_origins="http://localhost:3000 , http://localhost:8080 ")
        result = settings.cors_origins_list
        assert result == ["http://localhost:3000", "http://localhost:8080"]

    def test_empty_string(self):
        """Test empty string returns empty list."""
        settings = Settings(cors_origins="")
        result = settings.cors_origins_list
        assert result == []

    def test_whitespace_only(self):
        """Test whitespace-only returns empty list."""
        settings = Settings(cors_origins="   ")
        result = settings.cors_origins_list
        assert result == []


class TestGetSettings:
    """Tests for get_settings function."""

    def test_get_settings_returns_singleton(self):
        """Test that get_settings returns the same instance."""
        # Clear the cache first
        get_settings.cache_clear()
        settings1 = get_settings()
        settings2 = get_settings()
        assert settings1 is settings2

    def test_get_settings_cached(self):
        """Test that get_settings uses caching."""
        get_settings.cache_clear()
        # First call
        result1 = get_settings()
        # Second call should return cached result
        result2 = get_settings()

        # Verify they're the same object (cached)
        assert result1 is result2

    @patch.dict("ai_middleware.config.settings.Settings.model_config", {"env_file": ".env.test"})
    def test_settings_from_env(self):
        """Test loading settings from environment variables."""
        with patch.dict("os.environ", {"HOST": "127.0.0.1", "PORT": "9000"}, clear=False):
            settings = Settings()
            # Note: pydantic_settings handles env vars, but the test verifies the mechanism works
            assert settings.host == "127.0.0.1"