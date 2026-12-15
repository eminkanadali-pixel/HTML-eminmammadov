"""İstifadəçi vəziyyəti servisi (ulduz, oxunmuş, müraciət statusu, tarixçə)."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from ..db.connection import state_connection

VALID_FIELDS = ("star", "read", "status", "archived")
MAX_VALUE_LEN = 100


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def load_state() -> dict[str, dict[str, str]]:
    with state_connection() as conn:
        out: dict[str, dict[str, str]] = {}
        for row in conn.execute("SELECT uid, field, value FROM state"):
            out.setdefault(str(row["uid"]), {})[str(row["field"])] = str(row["value"] or "")
        return out


def starred_items() -> list[dict[str, Any]]:
    with state_connection() as conn:
        rows = conn.execute(
            "SELECT item_json FROM state WHERE field='star' AND value='1' "
            "AND item_json IS NOT NULL AND item_json<>''"
        ).fetchall()
    items: list[dict[str, Any]] = []
    for row in rows:
        try:
            parsed = json.loads(row["item_json"])
        except (TypeError, ValueError):
            continue
        if isinstance(parsed, dict):
            items.append(parsed)
    return items


def state_payload() -> dict[str, Any]:
    return {"state": load_state(), "items": starred_items()}


def set_state(
    uid: str,
    field: str,
    value: str,
    item: dict[str, Any] | None = None,
) -> bool:
    if not uid or field not in VALID_FIELDS:
        raise ValueError("uid/field")
    item_json = None
    if field in ("star", "status") and isinstance(item, dict):
        item_json = json.dumps(item, ensure_ascii=False)
    clean_value = str(value)[:MAX_VALUE_LEN]
    stamp = _now()
    with state_connection() as conn:
        previous = conn.execute(
            "SELECT value FROM state WHERE uid=? AND field=?", (str(uid), field)
        ).fetchone()
        conn.execute(
            "INSERT INTO state (uid, field, value, item_json, ts) VALUES (?,?,?,?,?) "
            "ON CONFLICT(uid, field) DO UPDATE SET value=excluded.value, "
            "item_json=excluded.item_json, ts=excluded.ts",
            (str(uid), field, clean_value, item_json, stamp),
        )
        if field == "status" and (not previous or previous["value"] != clean_value):
            conn.execute(
                "INSERT INTO state_history (uid, field, value, item_json, ts) "
                "VALUES (?,?,?,?,?)",
                (str(uid), field, clean_value, item_json, stamp),
            )
        conn.commit()
    return True


def bulk_set_state(updates: list[dict[str, Any]]) -> int:
    """Bir neçə state dəyişikliyini ardıcıl tətbiq edir (maks. 500)."""
    count = 0
    for update in updates:
        set_state(
            str(update.get("uid") or ""),
            str(update.get("field") or ""),
            str(update.get("value") if update.get("value") is not None else "1"),
            update.get("item") if isinstance(update.get("item"), dict) else None,
        )
        count += 1
    return count


def status_history(limit: int = 50) -> list[dict[str, Any]]:
    with state_connection() as conn:
        rows = conn.execute(
            "SELECT id, uid, value, item_json, ts FROM state_history "
            "WHERE field='status' ORDER BY id DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
    out: list[dict[str, Any]] = []
    for row in rows:
        item: dict[str, Any] = {}
        try:
            loaded = json.loads(row["item_json"]) if row["item_json"] else {}
            if isinstance(loaded, dict):
                item = loaded
        except (TypeError, ValueError):
            item = {}
        out.append(
            {
                "id": row["id"],
                "uid": row["uid"],
                "value": row["value"],
                "ts": row["ts"],
                "title": item.get("title", ""),
                "company": item.get("company", ""),
                "url": item.get("url", ""),
            }
        )
    return out


def state_summary() -> dict[str, Any]:
    """Dashboard üçün qısa state statistikası."""
    with state_connection() as conn:
        rows = conn.execute("SELECT field, value, COUNT(*) c FROM state GROUP BY field, value")
        summary: dict[str, Any] = {"starred": 0, "read": 0, "applied": 0, "statuses": {}}
        for row in rows:
            field, value, count = str(row["field"]), str(row["value"] or ""), int(row["c"])
            if field == "star" and value == "1":
                summary["starred"] = count
            elif field == "read" and value == "1":
                summary["read"] = count
            elif field == "status" and value:
                summary["applied"] += count
                summary["statuses"][value] = count
        return summary
