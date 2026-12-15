"""Şirkət kataloqu endpoint-ləri."""

from fastapi import APIRouter

from ..schemas import CompaniesResponse
from ..services import companies as companies_service

router = APIRouter(prefix="/api", tags=["companies"])


@router.get("/companies", response_model=CompaniesResponse)
def companies():
    return {"ok": True, **companies_service.company_summary()}
