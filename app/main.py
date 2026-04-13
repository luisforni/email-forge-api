from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.api.v1.endpoints.emails import router as email_router
from app.core.config import settings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Multi-provider email generation API using the Strategy pattern. "
        "Supports local LLMs (Ollama) and cloud providers (OpenAI, Anthropic, Groq). "
        "Generate sales, support, follow-up and welcome emails with tone control."
    ),
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(email_router, prefix="/api/v1/emails", tags=["emails"])


@app.get("/health", tags=["health"])
async def health():
    """Return application version and a simple liveness status."""
    return {"status": "ok", "version": settings.APP_VERSION}


@app.get("/", include_in_schema=False)
async def root():
    """Serve the single-page frontend."""
    return FileResponse(STATIC_DIR / "index.html")


if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
