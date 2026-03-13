"""Provider adapters for AI Middleware."""

from ai_middleware.adapters.base import BaseProvider

# Import after base to avoid circular dependencies
from ai_middleware.adapters.openai import OpenAIProvider
from ai_middleware.adapters.anthropic import AnthropicProvider
from ai_middleware.adapters.local import LocalProvider
from ai_middleware.adapters.registry import ProviderRegistry

# Register default providers
ProviderRegistry.register("openai", OpenAIProvider)
ProviderRegistry.register("anthropic", AnthropicProvider)
ProviderRegistry.register("local", LocalProvider)

__all__ = [
    "BaseProvider",
    "OpenAIProvider",
    "AnthropicProvider",
    "LocalProvider",
    "ProviderRegistry",
]