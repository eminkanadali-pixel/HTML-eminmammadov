"""Analitika və mənbə statistikası endpoint-ləri."""

from fastapi import APIRouter, Query

from ..schemas import AnalyticsSummaryResponse, SourceHealthResponse, SourceStatsResponse
from ..services import analytics as analytics_service
from ..services import daily_summary as daily_summary_service
from ..services import source_health as source_health_service

router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/analytics/summary", response_model=AnalyticsSummaryResponse)
def analytics_summary():
    return {"ok": True, **analytics_service.dashboard_summary()}


@router.get("/sources", response_model=SourceStatsResponse)
def sources(limit: int = Query(default=50, ge=1, le=500)):
    return {"ok": True, **analytics_service.source_stats(limit)}


@router.get("/sources/health", response_model=SourceHealthResponse)
def sources_health():
    return {"ok": True, **source_health_service.source_health()}


@router.get("/daily-summary")
def daily_summary():
    return {"ok": True, **daily_summary_service.daily_summary()}
