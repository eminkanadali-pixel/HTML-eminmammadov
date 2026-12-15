"""Ağıllı axtarış və CRM xülasəsi endpoint-ləri."""

from fastapi import APIRouter, Query

from ..schemas import ApplicationsSummaryResponse, SearchResponse
from ..services import applications as applications_service
from ..services import search as search_service

router = APIRouter(prefix="/api", tags=["search"])


@router.get("/search", response_model=SearchResponse)
def search_items(
    q: str = Query(default="", max_length=200),
    kind: str = "all",
    limit: int = Query(default=30, ge=1, le=100),
):
    result = search_service.search(q=q, kind=kind, limit=limit)
    return {"ok": True, **result}


@router.get("/applications/summary", response_model=ApplicationsSummaryResponse)
def applications_summary():
    return {"ok": True, **applications_service.pipeline_summary()}
