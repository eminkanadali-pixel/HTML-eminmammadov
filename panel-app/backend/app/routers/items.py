"""Elanlar (vakansiya, xəbər, öyrənmə, məkan)."""

from fastapi import APIRouter, Query

from ..errors import ApiError
from ..schemas import ItemDetailResponse, ItemsResponse
from ..services import items as items_service
from ..services import snapshots as snapshots_service

router = APIRouter(prefix="/api", tags=["items"])


@router.get("/items", response_model=ItemsResponse)
def items(
    kind: str = "all",
    q: str = Query(default="", max_length=200),
    hours: int = Query(default=0, ge=0, le=24 * 365),
    new: bool = False,
    star: bool = False,
    status: bool = False,
    unread: bool = False,
    status_value: str = Query(default="", max_length=60),
    company: str = Query(default="", max_length=200),
    location: str = Query(default="", max_length=120),
    source: str = Query(default="", max_length=120),
    deadline: str = Query(default="", max_length=20),
    date_from: str = Query(default="", max_length=10),
    date_to: str = Query(default="", max_length=10),
    archived: bool | None = False,
    include_closed: bool = False,
    sort: str = Query(default="new", pattern="^(new|score|oldest)$"),
    diversify: bool = True,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    try:
        page = items_service.query_items_page(
            kind=kind,
            q=q,
            hours=hours,
            only_new=new,
            only_star=star,
            only_status=status,
            only_unread=unread,
            limit=limit,
            offset=offset,
            company=company.strip(),
            location=location.strip(),
            source=source.strip(),
            status_value=status_value.strip(),
            deadline=deadline.strip(),
            date_from=date_from.strip(),
            date_to=date_to.strip(),
            archived=bool(archived),
            include_closed=include_closed,
            sort=sort,
            diversify=diversify,
        )
    except ValueError as exc:
        raise ApiError("invalid_filter", "Tarix formatı YYYY-MM-DD olmalıdır", 422) from exc
    return {
        "ok": True,
        "items": page["items"],
        "counts": items_service.counts(),
        "total": page["total"],
        "limit": page["limit"],
        "offset": page["offset"],
        "has_more": page["has_more"],
        "page": (page["offset"] // max(1, page["limit"])) + 1,
        "page_size": page["limit"],
    }


@router.get("/items/facets")
def item_facets(
    kind: str = "all",
    q: str = Query(default="", max_length=200),
    hours: int = Query(default=0, ge=0, le=24 * 365),
):
    return {"ok": True, **items_service.query_items_facets(kind=kind, q=q, hours=hours)}


@router.get("/items/{uid}/snapshot")
def item_snapshot(uid: str):
    snap = snapshots_service.get_snapshot(uid)
    if snap is None:
        raise ApiError("not_found", "Oflayn nüsxə tapılmadı", 404)
    return {"ok": True, "snapshot": snap}


@router.post("/items/{uid}/snapshot")
def save_item_snapshot(
    uid: str,
    fetch_content: bool = True,
    refresh: bool = False,
):
    try:
        snap = snapshots_service.save_snapshot(uid, fetch_content=fetch_content, refresh=refresh)
    except ValueError as exc:
        raise ApiError("invalid_item", "Elan nüsxəsi yaradıla bilmədi", 422) from exc
    if snap is None:
        raise ApiError("not_found", "Elan tapılmadı", 404)
    return {"ok": True, "snapshot": snap}


@router.get("/items/{uid}", response_model=ItemDetailResponse)
def item_detail(uid: str):
    row = items_service.get_item(uid)
    if row is None:
        snap = snapshots_service.get_snapshot(uid)
        if snap and snap.get("item"):
            item = dict(snap["item"])
            item["offline"] = True
            return {"ok": True, "item": item}
        raise ApiError("not_found", "Elan tapılmadı", 404)
    return {"ok": True, "item": row}
