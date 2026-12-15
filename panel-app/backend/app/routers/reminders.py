"""Xatırlatma endpoint-ləri."""

from fastapi import APIRouter

from ..errors import ApiError
from ..schemas import (
    ReminderCreate,
    ReminderResponse,
    ReminderSnooze,
    RemindersResponse,
    ReminderUpdate,
)
from ..services import reminders as reminders_service

router = APIRouter(prefix="/api", tags=["reminders"])


@router.get("/reminders", response_model=RemindersResponse)
def list_reminders(
    include_done: bool = True,
    upcoming: bool = False,
):
    return {
        "ok": True,
        "items": reminders_service.list_reminders(
            include_done=include_done, upcoming_only=upcoming
        ),
    }


@router.post("/reminders", response_model=ReminderResponse)
def create_reminder(payload: ReminderCreate):
    try:
        reminder = reminders_service.create_reminder(payload.title, payload.due_at, payload.uid)
    except ValueError as exc:
        raise ApiError("invalid_reminder", "Xatırlatma məlumatı düzgün deyil", 422) from exc
    return {"ok": True, "item": reminder}


@router.patch("/reminders/{reminder_id}", response_model=ReminderResponse)
def update_reminder(reminder_id: int, payload: ReminderUpdate):
    try:
        reminder = reminders_service.update_reminder(
            reminder_id, title=payload.title, due_at=payload.due_at, done=payload.done
        )
    except ValueError as exc:
        raise ApiError("invalid_reminder", "Xatırlatma məlumatı düzgün deyil", 422) from exc
    if reminder is None:
        raise ApiError("not_found", "Xatırlatma tapılmadı", 404)
    return {"ok": True, "item": reminder}


@router.delete("/reminders/{reminder_id}")
def delete_reminder(reminder_id: int):
    if not reminders_service.delete_reminder(reminder_id):
        raise ApiError("not_found", "Xatırlatma tapılmadı", 404)
    return {"ok": True}


@router.post("/reminders/{reminder_id}/snooze", response_model=ReminderResponse)
def snooze_reminder(reminder_id: int, payload: ReminderSnooze | None = None):
    minutes = payload.minutes if payload else 60
    try:
        reminder = reminders_service.snooze_reminder(reminder_id, minutes)
    except ValueError as exc:
        raise ApiError("invalid_reminder", "Təxirə salma vaxtı düzgün deyil", 422) from exc
    if reminder is None:
        raise ApiError("not_found", "Xatırlatma tapılmadı", 404)
    return {"ok": True, "item": reminder}
