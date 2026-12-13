"""Elanlar (vakansiya, xəbər, öyrənmə, məkan)."""

from fastapi import APIRouter, Query

from .. import repository as repo

router = APIRouter(prefix="/api", tags=["items"])


@router.get("/items")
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
    rows = repo.query_items(
        kind=kind,
        q=q,
        hours=hours,
        only_new=new,
        only_star=star,
        only_status=status,
        limit=limit,
        offset=offset,
    )
    return {"ok": True, "items": rows, "counts": repo.counts()}
