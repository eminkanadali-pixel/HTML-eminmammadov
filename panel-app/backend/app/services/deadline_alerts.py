"""Avtomatik deadline xatırlatmaları: 7, 2 və 1 gün qalmış."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from ..db.connection import state_connection
from . import items as items_service
from . import opportunities as opportunities_service

MILESTONES = (7, 2, 1)


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _milestone_for(days_left: int) -> int | None:
    if days_left < 0:
        return None
    for milestone in sorted(MILESTONES):
        if days_left <= milestone:
            return milestone
    return None


def _collect(today: date) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        opportunities = opportunities_service.filter_opportunities()
    except Exception:  # noqa: BLE001
        opportunities = []
    for row in opportunities:
        deadline = opportunities_service.parse_deadline(row.get("deadline"))
        if deadline is None:
            continue
        days_left = (deadline - today).days
        milestone = _milestone_for(days_left)
        if milestone is None:
            continue
        rid = str(row.get("id") or row.get("official_url") or row.get("title") or "")
        rows.append(
            {
                "key": f"opp:{rid}:{milestone}",
                "source_kind": "opportunity",
                "uid": rid,
                "title": str(row.get("title") or "Son tarix"),
                "org": str(row.get("organization") or ""),
                "deadline": deadline.isoformat(),
                "days_left": days_left,
                "milestone": milestone,
                "url": str(row.get("official_url") or row.get("source_url") or ""),
            }
        )
    try:
        items = items_service.items_with_deadline(limit=1000)
    except Exception:  # noqa: BLE001
        items = []
    for item in items:
        raw = str(item.get("deadline") or "").strip()[:10]
        try:
            deadline = datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            continue
        days_left = (deadline - today).days
        milestone = _milestone_for(days_left)
        if milestone is None:
            continue
        uid = str(item.get("uid") or "")
        if not uid:
            continue
        rows.append(
            {
                "key": f"item:{uid}:{milestone}",
                "source_kind": "item",
                "uid": uid,
                "title": str(item.get("title") or "Elan son tarixi"),
                "org": str(item.get("company") or item.get("source") or ""),
                "deadline": deadline.isoformat(),
                "days_left": days_left,
                "milestone": milestone,
                "url": str(item.get("url") or ""),
            }
        )
    return rows


def sync_alerts(today: date | None = None) -> int:
    """Aktiv deadline-lar üçün milestone bildirişlərini bazaya yazır (təkrar yox)."""
    today = today or date.today()
    rows = _collect(today)
    stamp = _now()
    inserted = 0
    with state_connection() as conn:
        for row in rows:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO deadline_alerts "
                "(key, source_kind, uid, title, org, deadline, days_left, milestone, url, created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    row["key"],
                    row["source_kind"],
                    row["uid"],
                    row["title"],
                    row["org"],
                    row["deadline"],
                    row["days_left"],
                    row["milestone"],
                    row["url"],
                    stamp,
                ),
            )
            inserted += int(cursor.rowcount or 0)
        conn.commit()
    return inserted


def list_alerts(include_dismissed: bool = False) -> list[dict[str, Any]]:
    sync_alerts()
    today = date.today().isoformat()
    query = "SELECT * FROM deadline_alerts WHERE deadline >= ?"
    args: list[Any] = [today]
    if not include_dismissed:
        query += " AND dismissed = 0"
    query += " ORDER BY days_left ASC, deadline ASC, id DESC"
    with state_connection() as conn:
        rows = conn.execute(query, args).fetchall()
    return [
        {
            "id": int(row["id"]),
            "key": str(row["key"]),
            "source_kind": str(row["source_kind"]),
            "uid": str(row["uid"]),
            "title": str(row["title"]),
            "org": str(row["org"]),
            "deadline": str(row["deadline"]),
            "days_left": int(row["days_left"]),
            "milestone": int(row["milestone"]),
            "url": str(row["url"]),
            "dismissed": bool(row["dismissed"]),
            "created_at": str(row["created_at"]),
        }
        for row in rows
    ]


def dismiss_alert(alert_id: int) -> bool:
    with state_connection() as conn:
        cursor = conn.execute(
            "UPDATE deadline_alerts SET dismissed = 1, dismissed_at = ? WHERE id = ?",
            (_now(), int(alert_id)),
        )
        conn.commit()
        return bool(cursor.rowcount)
