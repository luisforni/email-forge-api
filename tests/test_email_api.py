import pytest
import respx
import httpx
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, AsyncMock
from app.main import app


@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_generate_email_ollama():
    from app.providers.ollama_provider import OllamaProvider
    from app.providers.base import GenerationResult

    mock_result = GenerationResult(
        text='{"subject": "Optimiza tu gestión con nuestro CRM", "body": "Estimado equipo,\\n\\nNos complace presentarles..."}',
        model="llama3.2",
        tokens_used=150
    )

    with patch.object(OllamaProvider, "is_available", new=AsyncMock(return_value=True)), \
         patch.object(OllamaProvider, "generate", new=AsyncMock(return_value=mock_result)):

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            r = await client.post("/api/v1/emails/generate", json={
                "tipo": "venta",
                "producto": "software CRM",
                "cliente": "empresa tecnológica",
                "tono": "formal",
                "provider": "ollama"
            })

    assert r.status_code == 200
    data = r.json()
    assert data["subject"] == "Optimiza tu gestión con nuestro CRM"
    assert data["provider_used"] == "ollama"
    assert data["model_used"] == "llama3.2"
    assert data["tokens_used"] == 150


@pytest.mark.asyncio
async def test_generate_email_unavailable_provider():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.post("/api/v1/emails/generate", json={
            "tipo": "soporte",
            "producto": "SaaS platform",
            "cliente": "startup",
            "tono": "casual",
            "provider": "openai"
        })
    assert r.status_code == 503


@pytest.mark.asyncio
async def test_list_providers():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        r = await client.get("/api/v1/emails/providers")
    assert r.status_code == 200
    data = r.json()
    assert "providers" in data
    assert len(data["providers"]) == 4
    names = [p["name"] for p in data["providers"]]
    assert set(names) == {"ollama", "openai", "anthropic", "groq"}


@pytest.mark.asyncio
async def test_generate_all_tonos():
    from app.providers.ollama_provider import OllamaProvider
    from app.providers.base import GenerationResult

    for tono in ["formal", "casual", "comercial"]:
        mock_result = GenerationResult(
            text=f'{{"subject": "Test {tono}", "body": "Body para tono {tono}."}}',
            model="llama3.2",
            tokens_used=100
        )
        with patch.object(OllamaProvider, "is_available", new=AsyncMock(return_value=True)), \
             patch.object(OllamaProvider, "generate", new=AsyncMock(return_value=mock_result)):

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                r = await client.post("/api/v1/emails/generate", json={
                    "tipo": "venta",
                    "producto": "producto test",
                    "cliente": "cliente test",
                    "tono": tono,
                    "provider": "ollama"
                })
        assert r.status_code == 200
        assert r.json()["tono"] == tono


@pytest.mark.asyncio
async def test_generate_all_tipos():
    from app.providers.ollama_provider import OllamaProvider
    from app.providers.base import GenerationResult

    for tipo in ["venta", "soporte", "seguimiento", "bienvenida"]:
        mock_result = GenerationResult(
            text=f'{{"subject": "Test {tipo}", "body": "Body para tipo {tipo}."}}',
            model="llama3.2",
            tokens_used=100
        )
        with patch.object(OllamaProvider, "is_available", new=AsyncMock(return_value=True)), \
             patch.object(OllamaProvider, "generate", new=AsyncMock(return_value=mock_result)):

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                r = await client.post("/api/v1/emails/generate", json={
                    "tipo": tipo,
                    "producto": "producto test",
                    "cliente": "cliente test",
                    "tono": "formal",
                    "provider": "ollama"
                })
        assert r.status_code == 200
        assert r.json()["tipo"] == tipo


@pytest.mark.asyncio
async def test_prompt_builder_content():
    """Verify prompts include tipo/tono context keywords."""
    from app.services.prompt_builder import build_prompt
    from app.schemas.email import EmailTipo, EmailTono

    prompt = build_prompt(
        tipo=EmailTipo.VENTA,
        producto="software CRM",
        cliente="empresa tecnológica",
        tono=EmailTono.COMERCIAL,
        idioma="español"
    )
    assert "software CRM" in prompt
    assert "empresa tecnológica" in prompt
    assert "comercial" in prompt
    assert "venta" in prompt


@pytest.mark.asyncio
async def test_parse_email_response_dirty_json():
    """Verify parse_email_response handles LLM output with surrounding text."""
    from app.services.prompt_builder import parse_email_response

    dirty = 'Here is the email:\n```json\n{"subject": "Hello", "body": "World"}\n```'
    result = parse_email_response(dirty)
    assert result["subject"] == "Hello"
    assert result["body"] == "World"
