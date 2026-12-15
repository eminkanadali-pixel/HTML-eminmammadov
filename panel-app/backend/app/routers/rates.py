"""Rəsmi valyuta məzənnələri endpoint-i (CBAR)."""

from fastapi import APIRouter

from ..schemas import RatesResponse
from ..services import rates as rates_service

router = APIRouter(prefix="/api", tags=["rates"])


@router.get("/rates", response_model=RatesResponse)
def rates(force: bool = False):
    return rates_service.get_rates(force=force)
