from fastapi import APIRouter, HTTPException, status
from app.schemas.email import EmailRequest, EmailResponse, ProvidersResponse
from app.services.email_service import email_service
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post(
    "/generate",
    response_model=EmailResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate email",
    description="Generate a professional email using the specified LLM provider."
)
async def generate_email(request: EmailRequest) -> EmailResponse:
    """Receive an ``EmailRequest``, delegate to ``email_service``, and return an ``EmailResponse``.

    Returns 503 if the requested provider is unavailable, 500 on any other error.
    """
    try:
        return await email_service.generate_email(request)
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))
    except Exception as e:
        logger.error(f"Email generation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Generation failed: {str(e)}"
        )


@router.get(
    "/providers",
    response_model=ProvidersResponse,
    summary="List providers",
    description="Returns all available LLM providers and their current status."
)
async def list_providers() -> ProvidersResponse:
    """Query every registered provider's availability and return a status list."""
    providers = await email_service.get_providers_status()
    return ProvidersResponse(providers=providers)
