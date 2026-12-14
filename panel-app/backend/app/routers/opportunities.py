"""Xaricdə iş / təhsil kataloqu."""

from fastapi import APIRouter, HTTPException, Query

from ..schemas import (
    DeadlineReportResponse,
    MetaResponse,
    OpportunitiesResponse,
    OpportunityHealthResponse,
)
from ..services import opportunities as opportunities_service

router = APIRouter(prefix="/api", tags=["opportunities"])


@router.get("/opportunities", response_model=OpportunitiesResponse)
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
    rows = opportunities_service.filter_opportunities(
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
    return {
        "ok": True,
        "items": rows,
        "total": len(rows),
        "meta": opportunities_service.opportunity_meta(),
    }


@router.get("/opportunity-health", response_model=OpportunityHealthResponse)
def opportunity_health():
    return {"ok": True, **opportunities_service.opportunity_health()}


@router.get("/deadline-report", response_model=DeadlineReportResponse)
def deadline_report(max_age_days: int = Query(default=30, ge=1, le=365)):
    return {"ok": True, **opportunities_service.deadline_report(max_age_days)}


@router.get("/meta", response_model=MetaResponse)
def meta():
    return {"ok": True, **opportunities_service.opportunity_meta()}
