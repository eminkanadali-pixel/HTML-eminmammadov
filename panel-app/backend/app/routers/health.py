"""Sağlamlıq, saylar və statistika."""

from fastapi import APIRouter, Query

from ..config import settings
from ..schemas import CountsResponse, HealthResponse, StatsResponse
from ..services import analytics as analytics_service
from ..services import items as items_service
from ..services import opportunities as opportunities_service
from ..services import state as state_service

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health():
    data = analytics_service.health()
    return {
        "status": "ok" if data["database"] == "ok" else "degraded",
        "service": settings.app_name,
        "version": settings.version,
        **data,
    }


@router.get("/counts", response_model=CountsResponse)
def counts():
    data = {key: dict(value) for key, value in items_service.counts().items()}
    items_total = sum(v.get("total", 0) for v in data.values())
    jobs = opportunities_service.filter_opportunities("job")
    education = opportunities_service.filter_opportunities("education")
    data["abroad_jobs"] = {"total": len(jobs), "new": 0}
    data["abroad_education"] = {"total": len(education), "new": 0}
    # "all" yalnız elan siyahısını (items) göstərir; kataloq ayrıca sayılır.
    data["all"] = {"total": items_total, "new": 0}
    marks = state_service.load_state()
    data["applied"] = {"total": sum(1 for v in marks.values() if v.get("status")), "new": 0}
    return {
        "ok": True,
        "counts": data,
        "generated_at": analytics_service.health().get("generated_at", ""),
    }


@router.get("/stats", response_model=StatsResponse)
def stats(days: int = Query(default=14, ge=1, le=90)):
    return {
        "ok": True,
        "stats": items_service.stats(days),
        "counts": items_service.counts(),
        "runs": items_service.run_history(6),
    }
