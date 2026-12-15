"""Müraciət CRM xülasəsi — statuslar, qeydlər və xatırlatmalarla birlikdə."""

from __future__ import annotations

from typing import Any

from . import items as items_service
from . import notes as notes_service
from . import reminders as reminders_service
from . import state as state_service

STATUS_LABELS = {
    "cv": "CV göndərdim",
    "reply": "Cavab gəldi",
    "interview": "Müsahibə",
    "no": "İmtina",
}


def pipeline_summary() -> dict[str, Any]:
    marks = state_service.load_state()
    starred = [uid for uid, fields in marks.items() if fields.get("star") == "1"]
    applied = [
        (uid, fields.get("status") or "") for uid, fields in marks.items() if fields.get("status")
    ]
    by_status: dict[str, int] = {key: 0 for key in STATUS_LABELS}
    for _, status in applied:
        by_status[status] = by_status.get(status, 0) + 1

    entries: list[dict[str, Any]] = []
    for uid, status in applied:
        item = items_service.get_item(uid)
        entries.append(
            {
                "uid": uid,
                "status": status,
                "status_label": STATUS_LABELS.get(status, status),
                "title": str(item.get("title") or uid) if item else uid,
                "company": str(item.get("company") or "") if item else "",
                "url": str(item.get("url") or "") if item else "",
                "match_score": int(item.get("match_score") or 0) if item else 0,
            }
        )
    entries.sort(key=lambda row: row["status"])
    notes_sum = notes_service.notes_summary()
    reminders = reminders_service.reminders_summary()
    total = len(applied)
    interview = by_status.get("interview", 0)
    replies = by_status.get("reply", 0) + interview
    return {
        "starred": len(starred),
        "applied": total,
        "by_status": by_status,
        "response_rate": round((replies / total) * 100) if total else 0,
        "entries": entries,
        "notes": notes_sum,
        "reminders": reminders,
    }
