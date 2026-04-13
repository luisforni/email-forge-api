import httpx
from typing import Optional
from app.providers.base import BaseEmailProvider, GenerationResult
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)


class OllamaProvider(BaseEmailProvider):
    """LLM provider that calls a locally running Ollama instance.

    No API key is required. The base URL is read from ``settings.OLLAMA_BASE_URL``
    (default: ``http://localhost:11434``). Availability is determined by reaching
    the ``/api/tags`` endpoint within a 5-second timeout.
    """

    name = "ollama"
    default_model = "llama3.2:1b"
    available_models = ["llama3.2:1b", "llama3.1:8b", "mistral:latest", "llama2:latest", "neural-chat:latest"]
    description = "Local LLM via Ollama — no API key required, runs on your machine"

    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL

    async def generate(self, prompt: str, model: Optional[str] = None) -> GenerationResult:
        """Send a non-streaming generation request to the Ollama ``/api/generate`` endpoint."""
        target_model = self.get_model(model)
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": target_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.7, "top_p": 0.9}
                }
            )
            response.raise_for_status()
            data = response.json()
            return GenerationResult(
                text=data["response"],
                model=target_model,
                tokens_used=data.get("eval_count")
            )

    async def is_available(self) -> bool:
        """Return True if the Ollama server responds on ``/api/tags``."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{self.base_url}/api/tags")
                return r.status_code == 200
        except Exception:
            return False
