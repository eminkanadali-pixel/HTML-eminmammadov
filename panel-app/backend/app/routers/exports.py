"""Kalendar (.ics) və export endpoint-ləri."""

from fastapi import APIRouter, Query
from fastapi.responses import Response

from ..services import exports as exports_service

router = APIRouter(prefix="/api", tags=["exports"])


@router.get("/calendar.ics")
def calendar_ics():
    body = exports_service.build_calendar()
    return Response(
        content=body,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="sexsi-komekci-deadlines.ics"'},
    )


@router.get("/export/items.csv")
def export_items_csv(
    kind: str = "all",
    q: str = "",
    limit: int = Query(default=1000, ge=1, le=5000),
):
    body = exports_service.export_items_csv(kind=kind, q=q, limit=limit)
    return Response(
        content=body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="sexsi-komekci-elans.csv"'},
    )


@router.get("/export/state.json")
def export_state_json():
    body = exports_service.export_state_json()
    return Response(
        content=body,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="sexsi-komekci-state.json"'},
    )


@router.get("/export/snapshot.json")
def export_snapshot_json():
    body = exports_service.export_snapshot_json()
    return Response(
        content=body,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="sexsi-komekci-snapshot.json"'},
    )
