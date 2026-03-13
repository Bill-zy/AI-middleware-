"""Settings configuration for AI Middleware."""

import os
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def get_env_file_path() -> str | None:
    """Get the path to .env file in the project root."""
    # Try multiple locations to find .env file
    possible_paths = [
        Path(__file__).parent.parent.parent / ".env",  # src/ai_middleware/config -> project root
        Path.cwd() / ".env",  # current working directory
        Path(__file__).parent / ".env",  # config directory
    ]

    for env_path in possible_paths:
        if env_path.exists():
            return str(env_path)

    return None


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=get_env_file_path(),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server Configuration
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    workers: int = 1

    # OpenAI Configuration
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_default_model: str = "gpt-4-turbo"

    # Anthropic Configuration
    anthropic_api_key: str = ""
    anthropic_base_url: str = "https://api.anthropic.com/v1"
    anthropic_default_model: str = "claude-3"

    # Local/OLLama Configuration
    local_provider_url: str = "http://localhost:11434"

    # API Keys for authentication
    api_keys: list[str] = []

    # Provider URL Configuration
    local_base_url: str = "http://localhost:11434"
    local_default_model: str = "llama2"

    # Redis Configuration
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""

    # JWT Configuration
    jwt_secret_key: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30

    # Rate Limiting
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 60

    # Cache Configuration
    cache_ttl_seconds: int = 300
    redis_url: str = ""
    cache_enabled: bool = True

    # Logging
    log_level: str = "INFO"
    log_file_path: str = "./logs/ai-middleware.log"

    # CORS
    cors_origins: str = "http://localhost:3000,http://localhost:8080"

    # Testing
    mock_mode: bool = False

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()