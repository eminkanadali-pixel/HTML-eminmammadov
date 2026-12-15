"""Şirkət kataloqu endpoint-ləri."""

from fastapi import APIRouter, Query

from ..schemas import CompaniesResponse
from ..services import companies as companies_service
from ..services import manual_watch as manual_watch_service

router = APIRouter(prefix="/api", tags=["companies"])


@router.get("/companies", response_model=CompaniesResponse)
def companies():
    return {"ok": True, **companies_service.company_summary()}


@router.get("/companies/stats")
def companies_stats(days: int = Query(default=90, ge=7, le=365)):
    return {"ok": True, **companies_service.company_job_stats(days)}


@router.get("/manual-watch")
def manual_watch():
    return {"ok": True, **manual_watch_service.list_manual_watch()}
