import httpx
from typing import Optional
from app.providers.base import BaseEmailProvider, GenerationResult
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class AnthropicProvider(BaseEmailProvider):
    """LLM provider that calls the Anthropic Messages API.

    Requires ``ANTHROPIC_API_KEY`` to be set. Uses the ``anthropic-version: 2023-06-01``
    header as mandated by the API. Availability is determined solely by the
    presence of the API key.
    """

    name = "anthropic"
    default_model = "claude-haiku-4-5-20251001"
    available_models = ["claude-haiku-4-5-20251001", "claude-sonnet-4-6", "claude-opus-4-6"]
    description = "Anthropic Claude models — requires ANTHROPIC_API_KEY"

    async def generate(self, prompt: str, model: Optional[str] = None) -> GenerationResult:
        """Send a messages request to ``/v1/messages``."""
        target_model = self.get_model(model)
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json"
                },
                json={
                    "model": target_model,
                    "max_tokens": 1000,
                    "messages": [{"role": "user", "content": prompt}]
                }
            )
            response.raise_for_status()
            data = response.json()
            return GenerationResult(
                text=data["content"][0]["text"],
                model=target_model,
                tokens_used=data["usage"]["input_tokens"] + data["usage"]["output_tokens"]
            )

    async def is_available(self) -> bool:
        """Return True if ``ANTHROPIC_API_KEY`` is configured."""
        return bool(settings.ANTHROPIC_API_KEY)
