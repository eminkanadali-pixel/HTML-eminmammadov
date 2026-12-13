# -*- coding: utf-8 -*-
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import repository as repo

ROOT = Path(__file__).resolve().parents[3]
DIST = ROOT / "panel-app" / "frontend" / "dist"

app = FastAPI(title="Şəxsi Köməkçi 2.0 API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173",
                   "http://localhost:4173", "http://127.0.0.1:4173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    h = repo.health()
    return {"status": "ok" if h["database"] == "ok" else "degraded",
            "service": "panel-app", "version": "0.2.0", **h}


@app.get("/api/counts")
def counts():
    c = repo.counts()
    opps = repo.load_opportunities()
    c["abroad_jobs"] = {"total": sum(1 for x in opps if x.get("kind") == "job"), "new": 0}
    c["abroad_education"] = {"total": sum(1 for x in opps if x.get("kind") == "education"), "new": 0}
    return {"ok": True, "counts": c, "generated_at": repo.health().get("generated_at", "")}


@app.get("/api/items")
def items(kind: str = "all", q: str = "", hours: int = 0,
          new: bool = False, star: bool = False,
          limit: int = Query(default=100, ge=1, le=500), offset: int = 0):
    rows = repo.query_items(kind=kind, q=q, hours=hours, only_new=new,
                            only_star=star, limit=limit, offset=offset)
    return {"ok": True, "items": rows, "counts": repo.counts()}


@app.get("/api/stats")
def stats(days: int = Query(default=14, ge=1, le=90)):
    return {"ok": True, "stats": repo.stats(days), "counts": repo.counts()}


@app.get("/api/opportunities")
def opportunities(kind: str = "", q: str = "", country: str = "",
                  level: str = "", funding: str = ""):
    if kind and kind not in ("job", "education"):
        raise HTTPException(status_code=400, detail="kind job|education olmalıdır")
    rows = repo.filter_opportunities(kind or None, q, country, level, funding)
    return {"ok": True, "items": rows, "total": len(rows), "meta": repo.opportunity_meta()}


@app.get("/api/meta")
def meta():
    return {"ok": True, **repo.opportunity_meta()}


@app.get("/api/state")
def get_state():
    return {"ok": True, "state": repo.load_state()}


@app.post("/api/state")
def post_state(payload: dict):
    try:
        repo.set_state(payload.get("uid"), payload.get("field"),
                       payload.get("value", "1"))
    except ValueError:
        raise HTTPException(status_code=400, detail="uid/field düzgün deyil")
    return {"ok": True}


if DIST.exists():
    app.mount("/", StaticFiles(directory=str(DIST), html=True), name="frontend")
else:
    @app.get("/")
    def root():
        return {"ok": True, "message": "Panel API işləyir. Frontend üçün Vite işlədin.",
                "docs": "/docs", "health": "/api/health"}
