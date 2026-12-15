"""Elanlar servisi — panel.db üzərində oxuma sorğuları və statistika."""

from __future__ import annotations

import time
from datetime import datetime, timedelta
from typing import Any

from ..db.connection import items_connection
from . import state as state_service


def diversify_by_company(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Vakansiyaları şirkətlər üzrə növbələşdirir — bir şirkət siyahını doldurmasın."""
    if len(rows) < 3:
        return rows
    groups: dict[str, list[dict[str, Any]]] = {}
    order: list[str] = []
    for row in rows:
        company = str(row.get("company") or "").strip().lower()
        if company in (
            "confidential",
            "gizli",
            "tap.az işəgötürən",
            "fərdi işəgötürən",
        ):
            company = ""
        key = "co:" + (company or str(row.get("source") or "other").strip().lower() or "other")
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(row)
    out: list[dict[str, Any]] = []
    while True:
        progressed = False
        for key in order:
            bucket = groups[key]
            if bucket:
                out.append(bucket.pop(0))
                progressed = True
        if not progressed:
            break
    return out


def _enrich_match(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from . import profile as profile_service

    return profile_service.enrich_with_match(rows)


def query_items(
    kind: str = "all",
    q: str = "",
    hours: int = 0,
    only_new: bool = False,
    only_star: bool = False,
    only_status: bool = False,
    limit: int = 100,
    offset: int = 0,
) -> list[dict[str, Any]]:
    with items_connection() as conn:
        if conn is None:
            return []
        where: list[str] = []
        args: list[Any] = []
        if kind and kind != "all":
            where.append("i.kind = ?")
            args.append(kind)
        if hours:
            ts = int((datetime.now() - timedelta(hours=hours)).timestamp())
            where.append("(i.published_ts = 0 OR i.published_ts >= ?)")
            args.append(ts)
        if q:
            like = "%" + q.lower() + "%"
            where.append(
                "(lower(i.title) LIKE ? OR lower(i.company) LIKE ? "
                "OR lower(i.tags) LIKE ? OR lower(i.source) LIKE ?)"
            )
            args.extend([like] * 4)
        if only_new:
            where.append("i.is_new = 1")
        sql = (
            "SELECT i.*, COALESCE(s1.value,'0') AS star, "
            "COALESCE(s2.value,'0') AS is_read FROM items i "
            "LEFT JOIN state s1 ON s1.uid=i.uid AND s1.field='star' "
            "LEFT JOIN state s2 ON s2.uid=i.uid AND s2.field='read' "
        )
        if where:
            sql += "WHERE " + " AND ".join(where) + " "
        job_mode = kind in ("jobs_az", "jobs_remote")
        sql += "ORDER BY i.published_ts DESC, i.first_seen DESC LIMIT ? OFFSET ?"
        fetch_limit = (
            max(int(limit), 3000)
            if (only_star or only_status)
            else (600 if job_mode else int(limit))
        )
        args.extend([fetch_limit, 0 if job_mode else int(offset)])
        rows = [dict(row) for row in conn.execute(sql, args).fetchall()]

    marks = state_service.load_state()
    out: list[dict[str, Any]] = []
    for row in rows:
        entry = marks.get(str(row.get("uid")), {})
        row["star"] = entry.get("star", row.get("star", "0"))
        row["is_read"] = entry.get("read", row.get("is_read", "0"))
        row["status"] = entry.get("status", "")
        if only_star and row["star"] != "1":
            continue
        if only_status and not row["status"]:
            continue
        out.append(row)
    if job_mode:
        out = diversify_by_company(out)
        start = int(offset)
        return _enrich_match(out[start : start + int(limit)])
    return _enrich_match(out[: int(limit)])


def get_item(uid: str) -> dict[str, Any] | None:
    """Tək elanı state sahələri ilə birlikdə qaytarır (tapılmasa None)."""
    with items_connection() as conn:
        if conn is None:
            return None
        row = conn.execute("SELECT * FROM items WHERE uid = ?", (str(uid),)).fetchone()
        if row is None:
            return None
        item = dict(row)
    marks = state_service.load_state().get(str(uid), {})
    item["star"] = marks.get("star", "0")
    item["is_read"] = marks.get("read", "0")
    item["status"] = marks.get("status", "")
    return _enrich_match([item])[0]


def counts() -> dict[str, dict[str, int]]:
    with items_connection() as conn:
        if conn is None:
            return {}
        out: dict[str, dict[str, int]] = {}
        for row in conn.execute("SELECT kind, COUNT(*) c, SUM(is_new) nw FROM items GROUP BY kind"):
            out[str(row["kind"])] = {"total": int(row["c"]), "new": int(row["nw"] or 0)}
        return out


def stats(days: int = 14) -> list[dict[str, Any]]:
    with items_connection() as conn:
        if conn is None:
            return []
        rows = conn.execute(
            "SELECT date(first_seen) d, kind, COUNT(*) c FROM items "
            "WHERE date(first_seen) >= date('now', ?) GROUP BY d, kind ORDER BY d",
            (f"-{int(days)} day",),
        ).fetchall()
        return [dict(row) for row in rows]


def run_history(limit: int = 6) -> list[dict[str, Any]]:
    with items_connection() as conn:
        if conn is None:
            return []
        rows = conn.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (int(limit),)).fetchall()
        return [dict(row) for row in rows]


def source_stats(limit: int = 50) -> list[dict[str, Any]]:
    """Mənbə üzrə elan sayı, yeni sayı və son görülmə vaxtı."""
    with items_connection() as conn:
        if conn is None:
            return []
        rows = conn.execute(
            "SELECT source, kind, COUNT(*) total, COALESCE(SUM(is_new), 0) new, "
            "MAX(first_seen) latest FROM items GROUP BY source, kind "
            "ORDER BY total DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        return [
            {
                "source": str(row["source"] or ""),
                "kind": str(row["kind"] or ""),
                "total": int(row["total"] or 0),
                "new": int(row["new"] or 0),
                "latest": str(row["latest"] or ""),
            }
            for row in rows
        ]


def freshness() -> dict[str, Any]:
    """Bazanın yaş/ypaşlıq göstəriciləri (dashboard üçün)."""
    with items_connection() as conn:
        if conn is None:
            return {"total": 0, "oldest_published": "", "newest_published": "", "last_seen": ""}
        row = conn.execute(
            "SELECT COUNT(*) total, "
            "MIN(CASE WHEN published_ts > 0 THEN published_ts END) AS oldest_ts, "
            "MAX(CASE WHEN published_ts > 0 THEN published_ts END) AS newest_ts, "
            "MAX(last_seen) AS last_seen FROM items"
        ).fetchone()
    total = int(row["total"] or 0)

    def as_date(ts: Any) -> str:
        if not ts:
            return ""
        return datetime.fromtimestamp(int(ts)).strftime("%Y-%m-%d")

    return {
        "total": total,
        "oldest_published": as_date(row["oldest_ts"]),
        "newest_published": as_date(row["newest_ts"]),
        "last_seen": str(row["last_seen"] or ""),
        "checked_at": int(time.time()),
    }
