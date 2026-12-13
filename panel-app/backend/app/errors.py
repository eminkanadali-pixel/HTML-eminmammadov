"""Vahid xəta formatı və FastAPI exception handler-ləri."""

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .logging_ctx import get_request_id

log = logging.getLogger("panel.errors")


class ApiError(Exception):
    """Tətbiq səviyyəli xəta (kod + HTTP status)."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def error_payload(code: str, message: str, detail=None) -> dict:
    body = {
        "error": {
            "code": code,
            "message": message,
            "request_id": get_request_id(),
        }
    }
    if detail is not None:
        body["detail"] = detail
    return body


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def _api_error(request: Request, exc: ApiError):
        log.warning("api_error code=%s path=%s", exc.code, request.url.path)
        return JSONResponse(
            error_payload(exc.code, exc.message, exc.message),
            status_code=exc.status_code,
        )

    @app.exception_handler(HTTPException)
    async def _http_error(request: Request, exc: HTTPException):
        code = f"http_{exc.status_code}"
        return JSONResponse(
            error_payload(code, str(exc.detail), exc.detail),
            status_code=exc.status_code,
            headers=exc.headers or None,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse(
            error_payload("validation_error", "Sorğu məlumatı düzgün deyil", exc.errors()),
            status_code=422,
        )

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        log.exception("unhandled error path=%s", request.url.path)
        return JSONResponse(
            error_payload("internal_error", "Daxili xəta"),
            status_code=500,
        )
