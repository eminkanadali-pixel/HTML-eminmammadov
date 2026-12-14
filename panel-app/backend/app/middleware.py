"""Request konteksti: request-id, log, təhlükəsizlik başlıqları, body limiti."""

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from .config import settings
from .logging_ctx import get_request_id, reset_request_id, set_request_id

log = logging.getLogger("panel.request")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}

CSP = (
    "default-src 'self'; "
    "img-src 'self' data:; "
    "style-src 'self' 'unsafe-inline'; "
    "script-src 'self'; "
    "connect-src 'self' http://127.0.0.1:8780 http://localhost:8780 https://api.github.com; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        force=True,
    )
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Hər sorğuya request-id verir, vaxtı ölçür və təhlükəsizlik başlıqları əlavə edir."""

    async def dispatch(self, request: Request, call_next) -> Response:
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
        token = set_request_id(rid)
        started = time.perf_counter()
        status = "-"
        try:
            response = await call_next(request)
            status = response.status_code
        except Exception:
            log.exception(
                "request failed method=%s path=%s rid=%s",
                request.method,
                request.url.path,
                rid,
            )
            raise
        finally:
            elapsed_ms = (time.perf_counter() - started) * 1000
            log.info(
                "%s %s -> %s %.1fms rid=%s",
                request.method,
                request.url.path,
                status,
                elapsed_ms,
                rid,
            )
            reset_request_id(token)

        response.headers["X-Request-ID"] = rid
        for key, value in SECURITY_HEADERS.items():
            response.headers.setdefault(key, value)
        if not request.url.path.startswith(("/docs", "/openapi")):
            response.headers.setdefault("Content-Security-Policy", CSP)
        return response


class BodyLimitMiddleware(BaseHTTPMiddleware):
    """Böyük POST gövdələrini rədd edir (yaddaş qoruması)."""

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.method in ("POST", "PUT", "PATCH"):
            length = request.headers.get("content-length")
            if length and length.isdigit() and int(length) > settings.max_body_bytes:
                return JSONResponse(
                    {
                        "detail": "Sorğu gövdəsi çox böyükdür",
                        "error": {
                            "code": "body_too_large",
                            "message": "Sorğu gövdəsi çox böyükdür",
                            "request_id": get_request_id(),
                        },
                    },
                    status_code=413,
                )
        return await call_next(request)
