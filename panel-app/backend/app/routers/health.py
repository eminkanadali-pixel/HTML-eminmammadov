"""Sağlamlıq, saylar və statistika."""

from fastapi import APIRouter, Query

from .. import repository as repo
from ..config import settings
from ..schemas import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health():
    data = repo.health()
    return {
        "status": "ok" if data["database"] == "ok" else "degraded",
        "service": settings.app_name,
        "version": settings.version,
        **data,
    }


@router.get("/counts")
def counts():
    data = repo.counts()
    items_total = sum(v.get("total", 0) for v in data.values())
    jobs = repo.filter_opportunities("job")
    education = repo.filter_opportunities("education")
    data["abroad_jobs"] = {"total": len(jobs), "new": 0}
    data["abroad_education"] = {"total": len(education), "new": 0}
    # "all" yalnız elan siyahısını (items) göstərir; kataloq ayrıca sayılır.
    data["all"] = {"total": items_total, "new": 0}
    state = repo.load_state()
    data["applied"] = {"total": sum(1 for v in state.values() if v.get("status")), "new": 0}
    return {
        "ok": True,
        "counts": data,
        "generated_at": repo.health().get("generated_at", ""),
    }


@router.get("/stats")
def stats(days: int = Query(default=14, ge=1, le=90)):
    return {
        "ok": True,
        "stats": repo.stats(days),
        "counts": repo.counts(),
        "runs": repo.run_history(6),
    }
