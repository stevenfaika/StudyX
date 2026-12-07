"""Application-wide configuration loaded from environment / .env file."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """All runtime configuration values."""

    # App metadata
    APP_NAME: str = "StudyX"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/studyx.db"

    # CORS — comma-separated frontend origins. Never use "*" in production.
    FRONTEND_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Auth
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Security
    MAX_UPLOAD_SIZE_MB: int = 20
    ALLOWED_UPLOAD_EXTENSIONS: str = "pdf,txt,md"

    # LLM agent
    LLM_PROVIDER: str = "mock"  # "mock" | "openai_compatible"
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_API_KEY: str = ""
    LLM_API_BASE: str = ""
    LLM_TIMEOUT_SECONDS: int = 30
    LLM_MAX_TOKENS: int = 1024
    LLM_TEMPERATURE: float = 0.2

    # Agent behaviour
    AGENT_MAX_MESSAGE_LENGTH: int = 5000

    # Agent tools
    TOOL_DEFAULT_TIMEOUT_SECONDS: int = 15
    WEB_SEARCH_PROVIDER: str = "none"  # "none" | "tavily"
    WEB_SEARCH_API_KEY: str = ""
    WEB_SEARCH_MAX_RESULTS: int = 5
    WEB_SEARCH_TIMEOUT_SECONDS: int = 15

    # User defaults
    DAILY_STUDY_HOURS_DEFAULT: int = 3

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ---------- Derived helpers ----------

    @property
    def upload_dir(self) -> Path:
        d = BACKEND_ROOT / "uploads"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def data_dir(self) -> Path:
        d = BACKEND_ROOT / "data"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @property
    def frontend_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.FRONTEND_ORIGINS.split(",") if origin.strip()]

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.ALLOWED_UPLOAD_EXTENSIONS.split(",") if ext.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
