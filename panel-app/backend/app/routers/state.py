"""İstifadəçi vəziyyəti (ulduz, oxunmuş, status)."""

from fastapi import APIRouter, Query

from .. import repository as repo
from ..errors import ApiError
from ..schemas import StateUpdate

router = APIRouter(prefix="/api", tags=["state"])


@router.get("/state")
def get_state():
    return {"ok": True, **repo.state_payload()}


@router.get("/status-history")
def status_history(limit: int = Query(default=50, ge=1, le=500)):
    return {"ok": True, "items": repo.status_history(limit)}


@router.post("/state")
def post_state(payload: StateUpdate):
    try:
        repo.set_state(payload.uid, payload.field, payload.value, payload.item)
    except ValueError as exc:
        raise ApiError("invalid_state", "uid/field düzgün deyil", 422) from exc
    return {"ok": True, **repo.state_payload()}
