"""Harness configuration.

All values are environment-driven so the same code works in CLI, tests and the
API. The harness never uses the application database: it creates its own
throw-away SQLite file so real student data is never read or modified.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parents[2]


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "").strip() or default)
    except ValueError:
        return default


def _csv(name: str) -> list[str]:
    return [item.strip().lower() for item in (os.getenv(name) or "").split(",") if item.strip()]


@dataclass(frozen=True)
class HarnessConfig:
    """Runtime settings for evaluation runs."""

    enabled: bool = field(default_factory=lambda: _env_bool("HARNESS_ENABLED", True))
    admin_emails: tuple[str, ...] = field(default_factory=lambda: tuple(_csv("HARNESS_ADMIN_EMAILS")))
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "HARNESS_DATABASE_URL",
            "sqlite+aiosqlite:///./data/harness/harness.db",
        )
    )
    report_dir: Path = field(
        default_factory=lambda: Path(os.getenv("HARNESS_REPORT_DIR", str(_BACKEND_ROOT / "reports" / "harness")))
    )
    max_concurrency: int = field(default_factory=lambda: _env_int("HARNESS_MAX_CONCURRENCY", 1))
    default_timeout_seconds: int = field(default_factory=lambda: _env_int("HARNESS_SCENARIO_TIMEOUT", 120))
    keep_database: bool = field(default_factory=lambda: _env_bool("HARNESS_KEEP_DB", False))

    def is_admin_email(self, email: str | None) -> bool:
        """Deny-by-default: an empty allow-list authorises nobody."""
        if not email:
            return False
        return email.strip().lower() in self.admin_emails

    @property
    def provider_mode(self) -> str:
        """Which LLM the harness will use. Mirrors the app setting."""
        return os.getenv("LLM_PROVIDER", "mock").strip().lower() or "mock"


def get_harness_config() -> HarnessConfig:
    return HarnessConfig()
