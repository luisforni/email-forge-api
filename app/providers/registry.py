from app.providers.base import BaseEmailProvider
from app.providers.ollama_provider import OllamaProvider
from app.providers.openai_provider import OpenAIProvider
from app.providers.anthropic_provider import AnthropicProvider
from app.providers.groq_provider import GroqProvider
from app.schemas.email import ProviderName


_registry: dict[str, BaseEmailProvider] = {
    ProviderName.OLLAMA: OllamaProvider(),
    ProviderName.OPENAI: OpenAIProvider(),
    ProviderName.ANTHROPIC: AnthropicProvider(),
    ProviderName.GROQ: GroqProvider(),
}


def get_provider(name: ProviderName) -> BaseEmailProvider:
    """Return the provider instance for the given ``name``.

    Raises ``ValueError`` if the name is not found in the registry.
    """
    provider = _registry.get(name)
    if not provider:
        raise ValueError(f"Provider '{name}' not found. Available: {list(_registry.keys())}")
    return provider


def get_all_providers() -> list[BaseEmailProvider]:
    """Return all registered provider instances."""
    return list(_registry.values())
