from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional


class EmailTipo(str, Enum):
    """Supported email types, each mapped to a distinct prompt context."""

    VENTA = "venta"
    SOPORTE = "soporte"
    SEGUIMIENTO = "seguimiento"
    BIENVENIDA = "bienvenida"


class EmailTono(str, Enum):
    """Available writing tones that shape the style of the generated email."""

    FORMAL = "formal"
    CASUAL = "casual"
    COMERCIAL = "comercial"


class ProviderName(str, Enum):
    """Identifiers for every registered LLM provider."""

    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GROQ = "groq"


class EmailRequest(BaseModel):
    """Request body for the email generation endpoint."""

    tipo: EmailTipo = Field(..., description="Tipo de email a generar")
    producto: str = Field(..., description="Producto o servicio a mencionar", min_length=2, max_length=200)
    cliente: str = Field(..., description="Descripción del cliente objetivo", min_length=2, max_length=200)
    tono: EmailTono = Field(default=EmailTono.FORMAL, description="Tono del email")
    provider: ProviderName = Field(default=ProviderName.OLLAMA, description="Proveedor LLM a usar")
    model: Optional[str] = Field(default=None, description="Modelo específico (override del default del provider)")
    idioma: Optional[str] = Field(default="español", description="Idioma del email generado")

    model_config = {
        "json_schema_extra": {
            "example": {
                "tipo": "venta",
                "producto": "software CRM",
                "cliente": "empresa tecnológica",
                "tono": "formal",
                "provider": "ollama",
                "idioma": "español"
            }
        }
    }


class EmailResponse(BaseModel):
    """Response body returned after a successful email generation."""

    subject: str = Field(..., description="Asunto del email")
    body: str = Field(..., description="Cuerpo del email generado")
    provider_used: str = Field(..., description="Provider LLM utilizado")
    model_used: str = Field(..., description="Modelo LLM utilizado")
    tipo: str
    tono: str
    tokens_used: Optional[int] = Field(default=None)
    generation_time_ms: Optional[float] = Field(default=None)


class ProviderStatus(BaseModel):
    """Runtime status snapshot for a single LLM provider."""

    name: str
    available: bool
    default_model: str
    models: list[str]
    description: str


class ProvidersResponse(BaseModel):
    """Wrapper returned by the providers listing endpoint."""

    providers: list[ProviderStatus]
