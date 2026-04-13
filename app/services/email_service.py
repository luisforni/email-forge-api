import time
import logging
from app.schemas.email import EmailRequest, EmailResponse, ProviderStatus
from app.providers.registry import get_provider, get_all_providers
from app.services.prompt_builder import build_prompt, parse_email_response

logger = logging.getLogger(__name__)


class EmailGenerationService:
    """Orchestrates the full email generation pipeline.

    Responsibilities:
    - Resolve and validate the requested provider via the registry.
    - Delegate prompt construction to ``build_prompt``.
    - Invoke the provider's ``generate`` method and measure latency.
    - Parse the raw LLM output into a structured ``EmailResponse``.
    - Aggregate provider availability status for the health endpoint.
    """

    async def generate_email(self, request: EmailRequest) -> EmailResponse:
        """Run the end-to-end email generation flow for a single request.

        Raises ``RuntimeError`` if the requested provider is not available.
        """
        provider = get_provider(request.provider)

        if not await provider.is_available():
            raise RuntimeError(
                f"Provider '{request.provider}' is not available. "
                f"Check your configuration or try a different provider."
            )

        prompt = build_prompt(
            tipo=request.tipo,
            producto=request.producto,
            cliente=request.cliente,
            tono=request.tono,
            idioma=request.idioma or "español"
        )

        logger.info(f"Generating email | provider={request.provider} | tipo={request.tipo} | tono={request.tono}")
        start = time.monotonic()

        result = await provider.generate(prompt, model=request.model)

        elapsed_ms = (time.monotonic() - start) * 1000
        logger.info(f"Generation complete | model={result.model} | time={elapsed_ms:.0f}ms | tokens={result.tokens_used}")

        parsed = parse_email_response(result.text)

        return EmailResponse(
            subject=parsed.get("subject", "Email generado"),
            body=parsed.get("body", result.text),
            provider_used=request.provider,
            model_used=result.model,
            tipo=request.tipo,
            tono=request.tono,
            tokens_used=result.tokens_used,
            generation_time_ms=round(elapsed_ms, 2)
        )

    async def get_providers_status(self) -> list[ProviderStatus]:
        """Return the availability status of every registered provider."""
        statuses = []
        for provider in get_all_providers():
            available = await provider.is_available()
            statuses.append(ProviderStatus(
                name=provider.name,
                available=available,
                default_model=provider.default_model,
                models=provider.available_models,
                description=provider.description
            ))
        return statuses


email_service = EmailGenerationService()
