"""Mərkəzləşdirilmiş konfiqurasiya (env-driven, tipli)."""

import os
from dataclasses import dataclass, field
from typing import Final

DEFAULT_ORIGINS: Final[tuple[str, ...]] = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:8780",
    "http://127.0.0.1:8780",
)


def _csv(value: str, default: tuple[str, ...]) -> tuple[str, ...]:
    items = tuple(part.strip() for part in value.split(",") if part.strip())
    return items or default


def _int(value: str, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class Settings:
    app_name: str = "panel-app"
    version: str = "0.3.0"
    allowed_origins: tuple[str, ...] = field(default=DEFAULT_ORIGINS)
    update_origins: tuple[str, ...] = field(default=DEFAULT_ORIGINS)
    login_window: int = 60
    login_limit: int = 5
    update_min_interval: int = 30
    max_body_bytes: int = 1_000_000
    log_level: str = "INFO"
    catalog_cache_ttl: float = 5.0


def load_settings() -> Settings:
    return Settings(
        allowed_origins=_csv(os.getenv("PANEL_ALLOWED_ORIGINS", ""), DEFAULT_ORIGINS),
        update_origins=_csv(os.getenv("PANEL_UPDATE_ORIGINS", ""), DEFAULT_ORIGINS),
        login_window=_int(os.getenv("PANEL_LOGIN_WINDOW", "60"), 60),
        login_limit=_int(os.getenv("PANEL_LOGIN_LIMIT", "5"), 5),
        update_min_interval=_int(os.getenv("PANEL_UPDATE_MIN_INTERVAL", "30"), 30),
        max_body_bytes=_int(os.getenv("PANEL_MAX_BODY_BYTES", "1000000"), 1_000_000),
        log_level=os.getenv("PANEL_LOG_LEVEL", "INFO").upper(),
        catalog_cache_ttl=float(os.getenv("PANEL_CATALOG_CACHE_TTL", "5") or 5),
    )


settings = load_settings()
