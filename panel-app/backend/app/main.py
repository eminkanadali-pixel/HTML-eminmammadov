"""FastAPI tətbiqi — app factory + middleware + router-lər.

Struktur:
  config.py      — env-driven tipli konfiqurasiya
  schemas.py     — Pydantic sorğu modelləri
  security.py    — login rate limit
  errors.py      — vahid xəta formatı
  middleware.py  — request-id, log, təhlükəsizlik başlıqları, body limiti
  routers/       — health, items, opportunities, state, auth, admin
"""

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import auth
from .config import settings
from .errors import install_error_handlers
from .middleware import BodyLimitMiddleware, RequestContextMiddleware, configure_logging
from .paths import ROOT
from .routers import (
    admin_router,
    ai_router,
    analytics_router,
    auth_router,
    companies_router,
    exports_router,
    health_router,
    items_router,
    notes_router,
    notifications_router,
    opportunities_router,
    profile_router,
    rates_router,
    reminders_router,
    saved_searches_router,
    search_router,
    settings_router,
    state_router,
    system_router,
)
from .security import LOGIN_ATTEMPTS, LOGIN_LIMIT, LOGIN_WINDOW  # noqa: F401

DIST = Path(os.environ.get("PANEL_DIST_DIR", "") or (ROOT / "panel-app" / "frontend" / "dist"))


def create_app() -> FastAPI:
    configure_logging(settings.log_level)

    api = FastAPI(
        title="Şəxsi Köməkçi 2.0 API",
        version=settings.version,
        description="Şəxsi karyera və monitorinq paneli üçün lokal API.",
    )

    api.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    api.add_middleware(RequestContextMiddleware)
    api.add_middleware(BodyLimitMiddleware)

    @api.middleware("http")
    async def auth_guard(request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/") and not path.startswith("/api/auth/"):
            if auth.auth_required() and not auth.valid_session(
                request.cookies.get(auth.COOKIE_NAME)
            ):
                return JSONResponse({"detail": "Giriş tələb olunur"}, status_code=401)
        return await call_next(request)

    install_error_handlers(api)

    for router in (
        auth_router,
        ai_router,
        analytics_router,
        health_router,
        items_router,
        opportunities_router,
        profile_router,
        rates_router,
        notes_router,
        notifications_router,
        reminders_router,
        saved_searches_router,
        search_router,
        settings_router,
        companies_router,
        exports_router,
        state_router,
        system_router,
        admin_router,
    ):
        api.include_router(router)

    if DIST.exists():
        api.mount("/", StaticFiles(directory=str(DIST), html=True), name="frontend")
    else:

        @api.get("/")
        def root():
            return {
                "ok": True,
                "message": "Panel API işləyir. Frontend üçün Vite işlədin.",
                "docs": "/docs",
                "health": "/api/health",
            }

    return api


app = create_app()
