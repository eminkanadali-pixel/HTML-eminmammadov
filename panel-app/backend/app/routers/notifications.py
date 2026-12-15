"""Avtomatik deadline bildirişləri endpoint-ləri."""

from fastapi import APIRouter

from ..errors import ApiError
from ..services import deadline_alerts as alerts_service

router = APIRouter(prefix="/api", tags=["notifications"])


@router.get("/notifications/deadlines")
def list_deadline_notifications(include_dismissed: bool = False):
    rows = alerts_service.list_alerts(include_dismissed=include_dismissed)
    return {"ok": True, "total": len(rows), "items": rows}


@router.post("/notifications/deadlines/{alert_id}/dismiss")
def dismiss_deadline_notification(alert_id: int):
    if not alerts_service.dismiss_alert(alert_id):
        raise ApiError("not_found", "Bildiriş tapılmadı", 404)
    return {"ok": True}
