"""Analitika və mənbə statistikası endpoint-ləri."""

from fastapi import APIRouter, Query

from ..schemas import AnalyticsSummaryResponse, SourceStatsResponse
from ..services import analytics as analytics_service

router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/analytics/summary", response_model=AnalyticsSummaryResponse)
def analytics_summary():
    return {"ok": True, **analytics_service.dashboard_summary()}


@router.get("/sources", response_model=SourceStatsResponse)
def sources(limit: int = Query(default=50, ge=1, le=500)):
    return {"ok": True, **analytics_service.source_stats(limit)}
