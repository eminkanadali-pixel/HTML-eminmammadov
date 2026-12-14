"""Saxlanmış axtarış/filtr presetləri."""

from fastapi import APIRouter

from ..errors import ApiError
from ..schemas import (
    SavedSearchCreate,
    SavedSearchListResponse,
    SavedSearchResponse,
)
from ..services import saved_searches as saved_searches_service

router = APIRouter(prefix="/api", tags=["saved-searches"])


@router.get("/saved-searches", response_model=SavedSearchListResponse)
def list_saved_searches():
    return {"ok": True, "items": saved_searches_service.list_saved_searches()}


@router.post("/saved-searches", response_model=SavedSearchResponse)
def upsert_saved_search(payload: SavedSearchCreate):
    try:
        saved = saved_searches_service.upsert_saved_search(payload.name, payload.params)
    except ValueError as exc:
        raise ApiError("invalid_search", "Axtarış adı boş ola bilməz", 422) from exc
    return {"ok": True, "item": saved}


@router.delete("/saved-searches/{search_id}")
def delete_saved_search(search_id: int):
    if not saved_searches_service.delete_saved_search(search_id):
        raise ApiError("not_found", "Axtarış tapılmadı", 404)
    return {"ok": True}
