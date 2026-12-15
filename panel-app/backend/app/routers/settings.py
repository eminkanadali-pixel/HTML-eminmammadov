"""Bildiriş tənzimləmələri endpoint-ləri."""

from fastapi import APIRouter

from ..schemas import NotificationSettingsPayload, NotificationSettingsResponse
from ..services import settings as settings_service

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/notifications", response_model=NotificationSettingsResponse)
def get_notifications():
    data = settings_service.get_notify_settings()
    return {"ok": True, **data}


@router.put("/notifications", response_model=NotificationSettingsResponse)
def put_notifications(payload: NotificationSettingsPayload):
    data = settings_service.update_notify_settings(payload.keywords)
    return {"ok": True, **data}
