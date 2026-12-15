"""Elan üzrə qeydlər servisi (müraciət CRM-i üçün qeyd, müsahibə, tapşırıq)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..db.connection import state_connection

VALID_KINDS = ("note", "interview", "task", "contact")
MAX_BODY = 2000


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _serialize(row: Any) -> dict[str, Any]:
    return {
        "id": int(row["id"]),
        "uid": str(row["uid"]),
        "body": str(row["body"]),
        "kind": str(row["kind"] or "note"),
        "created_at": str(row["created_at"] or ""),
        "updated_at": str(row["updated_at"] or ""),
    }


def list_notes(uid: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
    query = "SELECT * FROM notes"
    args: list[Any] = []
    if uid:
        query += " WHERE uid = ?"
        args.append(str(uid))
    query += " ORDER BY id DESC LIMIT ?"
    args.append(max(1, min(500, int(limit))))
    with state_connection() as conn:
        rows = conn.execute(query, args).fetchall()
    return [_serialize(row) for row in rows]


def get_note(note_id: int) -> dict[str, Any] | None:
    with state_connection() as conn:
        row = conn.execute("SELECT * FROM notes WHERE id = ?", (int(note_id),)).fetchone()
    return _serialize(row) if row else None


def create_note(uid: str, body: str, kind: str = "note") -> dict[str, Any]:
    clean_uid = str(uid or "").strip()
    clean_body = str(body or "").strip()
    clean_kind = str(kind or "note").strip().lower()
    if not clean_uid:
        raise ValueError("uid")
    if not clean_body or len(clean_body) > MAX_BODY:
        raise ValueError("body")
    if clean_kind not in VALID_KINDS:
        raise ValueError("kind")
    stamp = _now()
    with state_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO notes (uid, body, kind, created_at, updated_at) VALUES (?,?,?,?,?)",
            (clean_uid, clean_body, clean_kind, stamp, stamp),
        )
        note_id = cursor.lastrowid
        if note_id is None:
            raise RuntimeError("notes insert failed")
        conn.commit()
        row = conn.execute("SELECT * FROM notes WHERE id = ?", (int(note_id),)).fetchone()
    return _serialize(row)


def update_note(
    note_id: int, body: str | None = None, kind: str | None = None
) -> dict[str, Any] | None:
    existing = get_note(note_id)
    if existing is None:
        return None
    new_body = existing["body"] if body is None else str(body).strip()
    new_kind = existing["kind"] if kind is None else str(kind).strip().lower()
    if not new_body or len(new_body) > MAX_BODY:
        raise ValueError("body")
    if new_kind not in VALID_KINDS:
        raise ValueError("kind")
    with state_connection() as conn:
        conn.execute(
            "UPDATE notes SET body = ?, kind = ?, updated_at = ? WHERE id = ?",
            (new_body, new_kind, _now(), int(note_id)),
        )
        conn.commit()
    return get_note(note_id)


def delete_note(note_id: int) -> bool:
    with state_connection() as conn:
        cursor = conn.execute("DELETE FROM notes WHERE id = ?", (int(note_id),))
        conn.commit()
        return bool(cursor.rowcount)


def notes_summary() -> dict[str, Any]:
    with state_connection() as conn:
        total = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        rows = conn.execute(
            "SELECT uid, COUNT(*) c FROM notes GROUP BY uid ORDER BY c DESC LIMIT 10"
        ).fetchall()
    return {
        "total": int(total or 0),
        "top": [{"uid": str(r["uid"]), "count": int(r["c"])} for r in rows],
    }
