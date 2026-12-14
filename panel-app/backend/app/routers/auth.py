"""Autentifikasiya endpoint-ləri."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from .. import auth
from ..schemas import AuthStatusResponse, LoginRequest
from ..security import login_allowed

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.get("/status", response_model=AuthStatusResponse)
def auth_status(request: Request):
    required = auth.auth_required()
    authed = (not required) or auth.valid_session(request.cookies.get(auth.COOKIE_NAME))
    return {"ok": True, "required": required, "authenticated": authed}


@router.post("/login")
def auth_login(request: Request, payload: LoginRequest):
    if not auth.auth_required():
        return {"ok": True, "required": False}
    ip = request.client.host if request.client else "unknown"
    if not login_allowed(ip):
        raise HTTPException(status_code=429, detail="Çox cəhd; bir az sonra yoxlayın")
    if not auth.verify_password(payload.password):
        raise HTTPException(status_code=401, detail="Parol yanlışdır")
    token = auth.issue_session()
    response = JSONResponse({"ok": True, "required": True})
    response.set_cookie(
        auth.COOKIE_NAME,
        token,
        max_age=auth.SESSION_TTL,
        httponly=True,
        samesite="lax",
        path="/",
    )
    return response


@router.post("/logout")
def auth_logout():
    response = JSONResponse({"ok": True})
    response.delete_cookie(auth.COOKIE_NAME, path="/")
    return response
