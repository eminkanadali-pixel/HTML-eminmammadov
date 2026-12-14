"""Saxlanmış axtarış/filtr presetləri servisi."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from ..db.connection import state_connection


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _serialize(row: Any) -> dict[str, Any]:
    try:
        params = json.loads(row["params_json"]) if row["params_json"] else {}
    except (TypeError, ValueError):
        params = {}
    return {
        "id": int(row["id"]),
        "name": str(row["name"]),
        "params": params if isinstance(params, dict) else {},
        "created_at": str(row["created_at"] or ""),
        "updated_at": str(row["updated_at"] or ""),
    }


def list_saved_searches() -> list[dict[str, Any]]:
    with state_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, params_json, created_at, updated_at "
            "FROM saved_searches ORDER BY name COLLATE NOCASE"
        ).fetchall()
    return [_serialize(row) for row in rows]


def upsert_saved_search(name: str, params: dict[str, Any]) -> dict[str, Any]:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("name")
    stamp = _now()
    with state_connection() as conn:
        existing = conn.execute(
            "SELECT id, created_at FROM saved_searches WHERE name = ?", (clean_name,)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE saved_searches SET params_json = ?, updated_at = ? WHERE id = ?",
                (json.dumps(params, ensure_ascii=False), stamp, int(existing["id"])),
            )
            search_id = int(existing["id"])
        else:
            cursor = conn.execute(
                "INSERT INTO saved_searches (name, params_json, created_at, updated_at) "
                "VALUES (?, ?, ?, ?)",
                (clean_name, json.dumps(params, ensure_ascii=False), stamp, stamp),
            )
            if cursor.lastrowid is None:
                raise RuntimeError("saved_searches insert failed")
            search_id = int(cursor.lastrowid)
        conn.commit()
        row = conn.execute(
            "SELECT id, name, params_json, created_at, updated_at FROM saved_searches "
            "WHERE id = ?",
            (search_id,),
        ).fetchone()
    return _serialize(row)


def delete_saved_search(search_id: int) -> bool:
    with state_connection() as conn:
        cursor = conn.execute("DELETE FROM saved_searches WHERE id = ?", (int(search_id),))
        conn.commit()
        return bool(cursor.rowcount)


def get_saved_search(search_id: int) -> dict[str, Any] | None:
    with state_connection() as conn:
        row = conn.execute(
            "SELECT id, name, params_json, created_at, updated_at FROM saved_searches "
            "WHERE id = ?",
            (int(search_id),),
        ).fetchone()
    return _serialize(row) if row else None
