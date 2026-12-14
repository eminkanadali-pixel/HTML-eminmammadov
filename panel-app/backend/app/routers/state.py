"""İstifadəçi vəziyyəti (ulduz, oxunmuş, status)."""

from fastapi import APIRouter, Query

from ..errors import ApiError
from ..schemas import (
    BulkStateRequest,
    StateResponse,
    StateUpdate,
    StatusHistoryResponse,
)
from ..services import state as state_service

router = APIRouter(prefix="/api", tags=["state"])


@router.get("/state", response_model=StateResponse)
def get_state():
    return {"ok": True, **state_service.state_payload()}


@router.get("/status-history", response_model=StatusHistoryResponse)
def status_history(limit: int = Query(default=50, ge=1, le=500)):
    return {"ok": True, "items": state_service.status_history(limit)}


@router.post("/state", response_model=StateResponse)
def post_state(payload: StateUpdate):
    try:
        state_service.set_state(payload.uid, payload.field, payload.value, payload.item)
    except ValueError as exc:
        raise ApiError("invalid_state", "uid/field düzgün deyil", 422) from exc
    return {"ok": True, **state_service.state_payload()}


@router.post("/state/bulk", response_model=StateResponse)
def post_state_bulk(payload: BulkStateRequest):
    try:
        state_service.bulk_set_state([update.model_dump() for update in payload.updates])
    except ValueError as exc:
        raise ApiError("invalid_state", "uid/field düzgün deyil", 422) from exc
    return {"ok": True, **state_service.state_payload()}
