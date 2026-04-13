import httpx
from typing import Optional
from app.providers.base import BaseEmailProvider, GenerationResult
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class GroqProvider(BaseEmailProvider):
    """LLM provider that calls the Groq cloud inference API.

    Groq exposes an OpenAI-compatible ``/openai/v1/chat/completions`` endpoint
    and offers a generous free tier with very low latency. Requires ``GROQ_API_KEY``
    to be set. Availability is determined solely by the presence of that key.
    """

    name = "groq"
    default_model = "llama-3.3-70b-versatile"
    available_models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768", "gemma2-9b-it"]
    description = "Groq cloud inference — very fast, generous free tier, requires GROQ_API_KEY"

    async def generate(self, prompt: str, model: Optional[str] = None) -> GenerationResult:
        """Send a chat completion request to the Groq OpenAI-compatible endpoint."""
        target_model = self.get_model(model)
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}"},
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
        """Return True if ``GROQ_API_KEY`` is configured."""
        return bool(settings.GROQ_API_KEY)
