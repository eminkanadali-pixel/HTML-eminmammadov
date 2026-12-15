"""Xatırlatma (reminder) servisi."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from ..db.connection import state_connection

MAX_TITLE = 200


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def normalize_due(value: str) -> str:
    raw = str(value or "").strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw[:16] if "%H" in fmt else raw[:10], fmt)
            return dt.strftime("%Y-%m-%d") if fmt == "%Y-%m-%d" else dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    raise ValueError("due_at")


def _serialize(row: Any) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "uid": str(row["uid"] or ""),
        "title": str(row["title"]),
        "due_at": str(row["due_at"]),
        "done": bool(row["done"]),
        "created_at": str(row["created_at"] or ""),
        "updated_at": str(row["updated_at"] or ""),
    }


def list_reminders(include_done: bool = True, upcoming_only: bool = False) -> list[dict[str, Any]]:
    query = "SELECT * FROM reminders"
    clauses: list[str] = []
    args: list[Any] = []
    if not include_done:
        clauses.append("done = 0")
    if upcoming_only:
        clauses.append("due_at <= ?")
        args.append((datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d %H:%M"))
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    query += " ORDER BY done ASC, due_at ASC, id DESC LIMIT 500"
    with state_connection() as conn:
        rows = conn.execute(query, args).fetchall()
    return [_serialize(row) for row in rows]


def get_reminder(reminder_id: int) -> dict[str, Any] | None:
    with state_connection() as conn:
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (int(reminder_id),)).fetchone()
    return _serialize(row) if row else None


def create_reminder(title: str, due_at: str, uid: str = "") -> dict[str, Any]:
    clean_title = str(title or "").strip()
    if not clean_title or len(clean_title) > MAX_TITLE:
        raise ValueError("title")
    due = normalize_due(due_at)
    stamp = _now()
    with state_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO reminders (uid, title, due_at, done, created_at, updated_at) "
            "VALUES (?,?,?,0,?,?)",
            (str(uid or "")[:200], clean_title, due, stamp, stamp),
        )
        reminder_id = cursor.lastrowid
        if reminder_id is None:
            raise RuntimeError("reminders insert failed")
        conn.commit()
        row = conn.execute("SELECT * FROM reminders WHERE id = ?", (int(reminder_id),)).fetchone()
    return _serialize(row)


def update_reminder(
    reminder_id: int,
    *,
    title: str | None = None,
    due_at: str | None = None,
    done: bool | None = None,
) -> dict[str, Any] | None:
    existing = get_reminder(reminder_id)
    if existing is None:
        return None
    new_title = existing["title"] if title is None else str(title).strip()
    if not new_title or len(new_title) > MAX_TITLE:
        raise ValueError("title")
    new_due = existing["due_at"] if due_at is None else normalize_due(due_at)
    new_done = existing["done"] if done is None else bool(done)
    with state_connection() as conn:
        conn.execute(
            "UPDATE reminders SET title = ?, due_at = ?, done = ?, updated_at = ? WHERE id = ?",
            (new_title, new_due, 1 if new_done else 0, _now(), int(reminder_id)),
        )
        conn.commit()
    return get_reminder(reminder_id)


def snooze_reminder(reminder_id: int, minutes: int = 60) -> dict[str, Any] | None:
    """Xatırlatmanı verilən dəqiqə qədər təxirə salır (5 dəq – 30 gün)."""
    try:
        mins = int(minutes)
    except (TypeError, ValueError) as exc:
        raise ValueError("minutes") from exc
    if mins < 5 or mins > 43200:
        raise ValueError("minutes")
    existing = get_reminder(reminder_id)
    if existing is None:
        return None
    due = (datetime.now() + timedelta(minutes=mins)).strftime("%Y-%m-%d %H:%M")
    return update_reminder(reminder_id, due_at=due, done=False)


def delete_reminder(reminder_id: int) -> bool:
    with state_connection() as conn:
        cursor = conn.execute("DELETE FROM reminders WHERE id = ?", (int(reminder_id),))
        conn.commit()
        return bool(cursor.rowcount)


def reminders_summary() -> dict[str, Any]:
    rows = list_reminders()
    today = datetime.now().strftime("%Y-%m-%d")
    return {
        "total": len(rows),
        "open": sum(1 for row in rows if not row["done"]),
        "overdue": sum(1 for row in rows if not row["done"] and row["due_at"][:10] < today),
        "today": sum(1 for row in rows if not row["done"] and row["due_at"][:10] == today),
    }
