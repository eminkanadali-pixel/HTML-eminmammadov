"""Kalendar (.ics) və export servisləri."""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, date, datetime, timedelta
from typing import Any

from . import opportunities as opportunities_service


def _ics_escape(text: str) -> str:
    return (
        str(text or "")
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
        .replace("\r", "")
    )


def build_calendar(include_past: bool = False) -> str:
    """Aktiv imkanların son tarixlərindən all-day VEVENT-lər yaradır."""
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
    rows = opportunities_service.filter_opportunities()
    for row in rows:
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
        description = " · ".join(part for part in (org, note, url) if part)
        end = deadline + timedelta(days=1)
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{_ics_escape(rid)}@sexsi-komekci.local",
                f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{deadline.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
                f"SUMMARY:{_ics_escape(title)}",
                f"DESCRIPTION:{_ics_escape(description)}",
            ]
        )
        if url:
            lines.append(f"URL:{url.replace(chr(10), '')}")
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def export_items_csv(kind: str = "all", q: str = "", limit: int = 1000) -> str:
    from . import items as items_service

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
