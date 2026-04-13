from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class GenerationResult:
    """Holds the output of a single LLM generation call."""

    text: str
    model: str
    tokens_used: Optional[int] = None


class BaseEmailProvider(ABC):
    """Abstract base class that defines the Strategy interface for LLM providers.

    Every concrete provider must declare the class-level attributes
    ``name``, ``default_model``, ``available_models``, and ``description``,
    and implement the ``generate`` and ``is_available`` async methods.
    """

    name: str
    default_model: str
    available_models: list[str]
    description: str

    @abstractmethod
    async def generate(self, prompt: str, model: Optional[str] = None) -> GenerationResult:
        """Send ``prompt`` to the LLM and return the raw generation result."""

    @abstractmethod
    async def is_available(self) -> bool:
        """Return True if the provider is reachable and properly configured."""

    def get_model(self, override: Optional[str] = None) -> str:
        """Return ``override`` when provided, otherwise fall back to ``default_model``."""
        return override if override else self.default_model
