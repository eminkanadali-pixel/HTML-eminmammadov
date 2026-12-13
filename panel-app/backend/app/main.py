import asyncio
import os
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import auth
from . import repository as repo

ROOT = Path(__file__).resolve().parents[3]
DIST = ROOT / "panel-app" / "frontend" / "dist"
TOOLS = ROOT / "tools"
UPDATE_LOCK = threading.Lock()
UPDATE_STATE = {"running": False, "last_started": 0.0, "last_finished": ""}

app = FastAPI(title="Şəxsi Köməkçi 2.0 API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

LOGIN_WINDOW = 60
LOGIN_LIMIT = 5
LOGIN_ATTEMPTS: dict[str, deque] = {}


def _login_allowed(ip: str) -> bool:
    now = time.time()
    bucket = LOGIN_ATTEMPTS.setdefault(ip, deque())
    while bucket and now - bucket[0] > LOGIN_WINDOW:
        bucket.popleft()
    if len(bucket) >= LOGIN_LIMIT:
        return False
    bucket.append(now)
    return True


@app.middleware("http")
async def auth_guard(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and not path.startswith("/api/auth/"):
        if auth.auth_required() and not auth.valid_session(request.cookies.get(auth.COOKIE_NAME)):
            return JSONResponse({"detail": "Giriş tələb olunur"}, status_code=401)
    return await call_next(request)


@app.get("/api/auth/status")
def auth_status(request: Request):
    required = auth.auth_required()
    authed = (not required) or auth.valid_session(request.cookies.get(auth.COOKIE_NAME))
    return {"ok": True, "required": required, "authenticated": authed}


@app.post("/api/auth/login")
def auth_login(request: Request, payload: dict):
    if not auth.auth_required():
        return {"ok": True, "required": False}
    ip = request.client.host if request.client else "unknown"
    if not _login_allowed(ip):
        raise HTTPException(status_code=429, detail="Çox cəhd; bir az sonra yoxlayın")
    password = str(payload.get("password") or "")
    if not auth.verify_password(password):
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


@app.post("/api/auth/logout")
def auth_logout():
    response = JSONResponse({"ok": True})
    response.delete_cookie(auth.COOKIE_NAME, path="/")
    return response


@app.get("/api/health")
def health():
    h = repo.health()
    return {
        "status": "ok" if h["database"] == "ok" else "degraded",
        "service": "panel-app",
        "version": "0.2.0",
        **h,
    }


@app.get("/api/counts")
def counts():
    c = repo.counts()
    jobs = repo.filter_opportunities("job")
    education = repo.filter_opportunities("education")
    c["abroad_jobs"] = {"total": len(jobs), "new": 0}
    c["abroad_education"] = {"total": len(education), "new": 0}
    c["all"] = {"total": sum(v.get("total", 0) for v in c.values()), "new": 0}
    state = repo.load_state()
    c["applied"] = {"total": sum(1 for v in state.values() if v.get("status")), "new": 0}
    return {"ok": True, "counts": c, "generated_at": repo.health().get("generated_at", "")}


@app.get("/api/items")
def items(
    kind: str = "all",
    q: str = "",
    hours: int = 0,
    new: bool = False,
    star: bool = False,
    status: bool = False,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = 0,
):
    rows = repo.query_items(
        kind=kind,
        q=q,
        hours=hours,
        only_new=new,
        only_star=star,
        only_status=status,
        limit=limit,
        offset=offset,
    )
    return {"ok": True, "items": rows, "counts": repo.counts()}


@app.get("/api/stats")
def stats(days: int = Query(default=14, ge=1, le=90)):
    return {
        "ok": True,
        "stats": repo.stats(days),
        "counts": repo.counts(),
        "runs": repo.run_history(6),
    }


@app.get("/api/opportunities")
def opportunities(
    kind: str = "",
    q: str = "",
    country: str = "",
    level: str = "",
    funding: str = "",
    language: str = "",
    employment: str = "",
    visa: str = "",
    category: str = "",
    verified: bool = False,
    deadline_days: int = Query(default=0, ge=0, le=365),
):
    if kind and kind not in ("job", "education"):
        raise HTTPException(status_code=400, detail="kind job|education olmalıdır")
    rows = repo.filter_opportunities(
        kind or None,
        q,
        country,
        level,
        funding,
        language,
        employment,
        visa,
        category,
        verified,
        deadline_days,
    )
    return {"ok": True, "items": rows, "total": len(rows), "meta": repo.opportunity_meta()}


@app.get("/api/opportunity-health")
def opportunity_health():
    return {"ok": True, **repo.opportunity_health()}


@app.get("/api/deadline-report")
def deadline_report(max_age_days: int = Query(default=30, ge=1, le=365)):
    return {"ok": True, **repo.deadline_report(max_age_days)}


@app.get("/api/meta")
def meta():
    return {"ok": True, **repo.opportunity_meta()}


@app.get("/api/state")
def get_state():
    return {"ok": True, **repo.state_payload()}


@app.get("/api/status-history")
def get_status_history(limit: int = Query(default=50, ge=1, le=500)):
    return {"ok": True, "items": repo.status_history(limit)}


@app.post("/api/state")
def post_state(payload: dict):
    try:
        repo.set_state(
            payload.get("uid"), payload.get("field"), payload.get("value", "1"), payload.get("item")
        )
    except ValueError:
        raise HTTPException(status_code=400, detail="uid/field düzgün deyil") from None
    return {"ok": True, **repo.state_payload()}


def run_update():
    if not UPDATE_LOCK.acquire(blocking=False):
        return {"ok": False, "error": "Yeniləmə artıq gedir"}
    UPDATE_STATE["running"] = True
    UPDATE_STATE["last_started"] = time.time()
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    outputs = []
    try:
        for script in ("fetch_all.py", "make_dashboard.py", "make_site.py"):
            path = TOOLS / script
            if not path.exists():
                return {
                    "ok": False,
                    "error": f"{script} tapılmadı",
                    "output": "\n".join(outputs)[-2000:],
                }
            p = subprocess.run(
                [sys.executable, str(path)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
                env=env,
            )
            outputs.append(p.stdout.strip())
            if p.returncode != 0:
                return {
                    "ok": False,
                    "error": (p.stderr or p.stdout)[-800:],
                    "output": "\n".join(outputs)[-2000:],
                }
        UPDATE_STATE["last_finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        return {
            "ok": True,
            "output": "\n".join(outputs)[-2000:],
            "finished": UPDATE_STATE["last_finished"],
        }
    except Exception as exc:
        return {
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}",
            "output": "\n".join(outputs)[-2000:],
        }
    finally:
        UPDATE_STATE["running"] = False
        UPDATE_LOCK.release()


@app.post("/api/update")
async def update(request: Request):
    if request.headers.get("x-panel-action") != "update":
        raise HTTPException(status_code=403, detail="X-Panel-Action: update lazımdır")
    origin = request.headers.get("origin")
    allowed = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
        "http://localhost:8780",
        "http://127.0.0.1:8780",
    )
    if origin and origin not in allowed:
        raise HTTPException(status_code=403, detail="origin icazə vermir")
    now = time.time()
    if UPDATE_STATE["running"]:
        raise HTTPException(status_code=409, detail="Yeniləmə artıq gedir")
    if now - UPDATE_STATE["last_started"] < 30:
        raise HTTPException(status_code=429, detail="Yeniləmə çox tez-tez")
    return await asyncio.to_thread(run_update)


if DIST.exists():
    app.mount("/", StaticFiles(directory=str(DIST), html=True), name="frontend")
else:

    @app.get("/")
    def root():
        return {
            "ok": True,
            "message": "Panel API işləyir. Frontend üçün Vite işlədin.",
            "docs": "/docs",
            "health": "/api/health",
        }
