"""Kalendar (.ics) və export servisləri."""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any

from . import items as items_service
from . import opportunities as opportunities_service
from . import reminders as reminders_service

BAKU_TZ = timezone(timedelta(hours=4))


def _ics_escape(text: str) -> str:
    return (
        str(text or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
        .replace("\r", "")
    )


def _parse_iso_day(value: Any) -> date | None:
    raw = str(value or "").strip()[:10]
    if len(raw) != 10:
        return None
    try:
        return datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError:
        return None


def _utc_stamp(day: date, hour: int = 0, minute: int = 0) -> str:
    dt = datetime(day.year, day.month, day.day, hour, minute, tzinfo=BAKU_TZ).astimezone(UTC)
    return dt.strftime("%Y%m%dT%H%M%SZ")


def build_calendar(include_past: bool = False) -> str:
    """Proqram deadline-ləri, xatırlatmalar və vakansiya son tarixlərindən ICS yaradır."""
    today = date.today()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Sexsi Komekci 2.0//AZ//",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Şəxsi Köməkçi — Son tarixlər",
        "X-WR-TIMEZONE:Asia/Baku",
    ]
    seen_uids: set[str] = set()

    def add_event(
        uid: str,
        title: str,
        description: str,
        *,
        day: date,
        url: str = "",
        timed: tuple[int, int] | None = None,
    ) -> None:
        if uid in seen_uids:
            return
        seen_uids.add(uid)
        lines.append("BEGIN:VEVENT")
        lines.append(f"UID:{_ics_escape(uid)}")
        lines.append(f"DTSTAMP:{stamp}")
        if timed:
            start = _utc_stamp(day, timed[0], timed[1])
            end_dt = datetime(
                day.year, day.month, day.day, timed[0], timed[1], tzinfo=BAKU_TZ
            ) + timedelta(minutes=30)
            end = end_dt.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
            lines.append(f"DTSTART:{start}")
            lines.append(f"DTEND:{end}")
        else:
            lines.append(f"DTSTART;VALUE=DATE:{day.strftime('%Y%m%d')}")
            lines.append(f"DTEND;VALUE=DATE:{(day + timedelta(days=1)).strftime('%Y%m%d')}")
        lines.append(f"SUMMARY:{_ics_escape(title)}")
        lines.append(f"DESCRIPTION:{_ics_escape(description)}")
        if url:
            lines.append(f"URL:{url.replace(chr(10), '')}")
        lines.append("END:VEVENT")

    # 1) Proqram / təqaüd / təhsil imkanları
    for row in opportunities_service.filter_opportunities():
        deadline = opportunities_service.parse_deadline(row.get("deadline"))
        if deadline is None:
            continue
        if deadline < today and not include_past:
            continue
        rid = str(row.get("id") or row.get("official_url") or row.get("title") or "event")
        title = str(row.get("title") or "Son tarix")
        org = str(row.get("organization") or "")
        url = str(row.get("official_url") or row.get("source_url") or "")
        note = str(row.get("deadline_note") or "")
        description = " · ".join(part for part in ("Proqram son tarixi", org, note, url) if part)
        add_event(f"opp-{rid}@sexsi-komekci.local", title, description, day=deadline, url=url)

    # 2) Xatırlatmalar (tamamlanmamış)
    try:
        reminders = reminders_service.list_reminders(include_done=False)
    except Exception:  # noqa: BLE001 - xatırlatma olmadıqda ICS yenə qaytarılır
        reminders = []
    for reminder in reminders:
        due_raw = str(reminder.get("due_at") or "")
        day = _parse_iso_day(due_raw)
        if day is None:
            continue
        if day < today and not include_past:
            continue
        timed: tuple[int, int] | None = None
        if len(due_raw) >= 16 and due_raw[10] in (" ", "T"):
            try:
                timed = (int(due_raw[11:13]), int(due_raw[14:16]))
            except ValueError:
                timed = None
        title = str(reminder.get("title") or "Xatırlatma")
        description = " · ".join(part for part in ("Xatırlatma", due_raw, "Şəxsi Köməkçi") if part)
        add_event(
            f"reminder-{reminder.get('id')}@sexsi-komekci.local",
            title,
            description,
            day=day,
            timed=timed,
        )

    # 3) Vakansiya / elan son tarixləri
    try:
        items = items_service.items_with_deadline()
    except Exception:  # noqa: BLE001
        items = []
    for item in items:
        day = _parse_iso_day(item.get("deadline"))
        if day is None:
            continue
        if day < today and not include_past:
            continue
        uid = str(item.get("uid") or "")
        if not uid:
            continue
        title = str(item.get("title") or "Elan son tarixi")
        company = str(item.get("company") or item.get("source") or "")
        url = str(item.get("url") or "")
        description = " · ".join(
            part for part in ("Elan üzrə müraciət son tarixi", company, url) if part
        )
        add_event(f"item-{uid}@sexsi-komekci.local", title, description, day=day, url=url)

    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def export_items_csv(kind: str = "all", q: str = "", limit: int = 1000) -> str:
    rows = items_service.query_items(kind=kind or "all", q=q, limit=max(1, min(5000, int(limit))))
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "uid",
            "kind",
            "title",
            "company",
            "location",
            "salary",
            "source",
            "published",
            "url",
            "source_url",
            "status",
            "match_score",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row.get("uid", ""),
                row.get("kind", ""),
                row.get("title", ""),
                row.get("company", ""),
                row.get("location", ""),
                row.get("salary", ""),
                row.get("source", ""),
                row.get("published", ""),
                row.get("url", ""),
                row.get("source_url", ""),
                row.get("status", ""),
                row.get("match_score", 0),
            ]
        )
    return buffer.getvalue()


def export_state_json() -> str:
    from . import notes as notes_service
    from . import profile as profile_service
    from . import saved_searches as saved_searches_service
    from . import state as state_service

    payload: dict[str, Any] = {
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "state": state_service.load_state(),
        "starred_items": state_service.starred_items(),
        "status_history": state_service.status_history(500),
        "saved_searches": saved_searches_service.list_saved_searches(),
        "notes": notes_service.list_notes(limit=500),
        "profile": profile_service.get_profile(),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def export_snapshot_json() -> str:
    """Lokal/oflayn istifadə üçün tam (şəxsi) JSON snapshot."""
    from . import notes as notes_service
    from . import profile as profile_service
    from . import reminders as reminders_service
    from . import state as state_service

    items = items_service.query_items(kind="all", limit=1000)
    payload: dict[str, Any] = {
        "version": 1,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "state": state_service.load_state(),
        "items": items,
        "reminders": reminders_service.list_reminders(include_done=True),
        "profile": profile_service.get_profile(),
        "notes": notes_service.list_notes(limit=500),
    }
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
