"""Elanlar (vakansiya, xəbər, öyrənmə, məkan)."""

from fastapi import APIRouter, Query

from ..errors import ApiError
from ..schemas import ItemDetailResponse, ItemsResponse
from ..services import items as items_service

router = APIRouter(prefix="/api", tags=["items"])


@router.get("/items", response_model=ItemsResponse)
def items(
    kind: str = "all",
    q: str = "",
    hours: int = Query(default=0, ge=0, le=24 * 365),
    new: bool = False,
    star: bool = False,
    status: bool = False,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    rows = items_service.query_items(
        kind=kind,
        q=q,
        hours=hours,
        only_new=new,
        only_star=star,
        only_status=status,
        limit=limit,
        offset=offset,
    )
    return {"ok": True, "items": rows, "counts": items_service.counts()}


@router.get("/items/{uid}", response_model=ItemDetailResponse)
def item_detail(uid: str):
    row = items_service.get_item(uid)
    if row is None:
        raise ApiError("not_found", "Elan tapılmadı", 404)
    return {"ok": True, "item": row}
