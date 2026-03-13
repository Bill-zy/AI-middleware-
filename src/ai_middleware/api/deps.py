"""Dependency injection for API routes."""

from ai_middleware.adapters.registry import ProviderRegistry
from ai_middleware.config.settings import get_settings


settings = get_settings()


def get_provider(name: str = "openai"):
    """Get a provider instance by name.

    Args:
        name: Provider name (default: openai)

    Returns:
        Provider instance
    """
    # Get API key based on provider
    if name == "openai":
        api_key = settings.openai_api_key
    elif name == "anthropic":
        api_key = settings.anthropic_api_key
    else:
        api_key = ""

    return ProviderRegistry.get(name, api_key=api_key)


def get_openai_provider():
    """Get OpenAI provider instance."""
    return ProviderRegistry.get("openai", api_key=settings.openai_api_key)