"""Provider registry for AI Middleware."""

from typing import Any, Type

from .base import BaseProvider


class ProviderRegistry:
    """Registry for managing AI providers."""

    _providers: dict[str, Type[BaseProvider]] = {}

    @classmethod
    def register(cls, name: str, provider_class: Type[BaseProvider]) -> None:
        """Register a provider class.

        Args:
            name: Provider identifier
            provider_class: Provider class to register (must extend BaseProvider)

        Raises:
            TypeError: If provider_class doesn't extend BaseProvider
        """
        if not issubclass(provider_class, BaseProvider):
            raise TypeError(
                f"Provider {name} must extend BaseProvider"
            )
        cls._providers[name] = provider_class

    @classmethod
    def get(cls, name: str, **kwargs: Any) -> BaseProvider:
        """Get an instance of a registered provider.

        Args:
            name: Provider identifier
            **kwargs: Arguments to pass to provider constructor

        Returns:
            Provider instance

        Raises:
            ValueError: If provider is not registered
        """
        if name not in cls._providers:
            available = ", ".join(cls._providers.keys()) or "none"
            raise ValueError(
                f"Provider '{name}' not registered. Available: {available}"
            )
        return cls._providers[name](**kwargs)

    @classmethod
    def list_all(cls) -> list[str]:
        """List all registered provider names.

        Returns:
            List of registered provider identifiers
        """
        return list(cls._providers.keys())

    @classmethod
    def unregister(cls, name: str) -> bool:
        """Unregister a provider.

        Args:
            name: Provider identifier

        Returns:
            True if provider was removed, False if not found
        """
        if name in cls._providers:
            del cls._providers[name]
            return True
        return False

    @classmethod
    def is_registered(cls, name: str) -> bool:
        """Check if a provider is registered.

        Args:
            name: Provider identifier

        Returns:
            True if provider is registered
        """
        return name in cls._providers