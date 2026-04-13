from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application-wide configuration loaded from environment variables and ``.env``.

    Cloud provider keys are optional — any key left empty disables that provider.
    Extra keys present in ``.env`` (e.g. model overrides) are silently ignored.
    """

    APP_NAME: str = "Email Forge API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    OLLAMA_BASE_URL: str = "http://localhost:11434"

    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    """Return the cached ``Settings`` singleton."""
    return Settings()


settings = get_settings()
