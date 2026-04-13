import httpx
from typing import Optional
from app.providers.base import BaseEmailProvider, GenerationResult
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class OpenAIProvider(BaseEmailProvider):
    """LLM provider that calls the OpenAI Chat Completions API.

    Requires ``OPENAI_API_KEY`` to be set. Availability is determined solely
    by the presence of that key — no network check is performed at startup.
    """

    name = "openai"
    default_model = "gpt-4o-mini"
    available_models = ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]
    description = "OpenAI GPT models — requires OPENAI_API_KEY"

    async def generate(self, prompt: str, model: Optional[str] = None) -> GenerationResult:
        """Send a chat completion request to ``/v1/chat/completions``."""
        target_model = self.get_model(model)
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": target_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                    "max_tokens": 1000
                }
            )
            response.raise_for_status()
            data = response.json()
            return GenerationResult(
                text=data["choices"][0]["message"]["content"],
                model=target_model,
                tokens_used=data["usage"]["total_tokens"]
            )

    async def is_available(self) -> bool:
        """Return True if ``OPENAI_API_KEY`` is configured."""
        return bool(settings.OPENAI_API_KEY)
