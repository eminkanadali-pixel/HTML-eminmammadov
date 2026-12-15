"""Elanlar servisi — panel.db üzərində oxuma sorğuları və statistika."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any

from ..db.connection import items_connection
from . import state as state_service

GENERIC_COMPANIES = ("confidential", "gizli", "tap.az işəgötürən", "fərdi işəgötürən")
SEEKER_PATTERNS = ("axtarıram", "iş axtarıram", "işə ehtiyac", "is axtariram", "iş axtaran")
VISIBLE_SQL = (
    "COALESCE(i.hidden,0)=0 AND COALESCE(i.closed,0)=0 "
    "AND lower(COALESCE(i.title,'')) NOT LIKE '%axtarıram%' "
    "AND lower(COALESCE(i.title,'')) NOT LIKE '%iş axtarıram%' "
    "AND lower(COALESCE(i.title,'')) NOT LIKE '%işə ehtiyac%' "
    "AND lower(COALESCE(i.title,'')) NOT LIKE '%is axtariram%'"
)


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


def _fts_query(q: str) -> str:
    tokens = re.findall(r"[0-9A-Za-zƏəÖöÜüĞğİıŞşÇç_+#.]+", q or "")
    return " ".join(f'"{token.replace(chr(34), "")}"*' for token in tokens[:12])


def _has_fts(conn: Any) -> bool:
    try:
        row = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='items_fts'"
        ).fetchone()
        return row is not None
    except Exception:  # noqa: BLE001 - FTS yoxdursa LIKE fallback
        return False


def _date_ts(value: str, *, end_of_day: bool = False) -> int:
    parsed = datetime.strptime(value, "%Y-%m-%d")
    if end_of_day:
        parsed = parsed + timedelta(days=1)
    return int(parsed.timestamp())


def _apply_state(
    row: dict[str, Any],
    entry: dict[str, str],
) -> dict[str, Any]:
    row["star"] = entry.get("star", "0")
    row["is_read"] = entry.get("read", "0")
    row["status"] = entry.get("status", "")
    row["archived"] = "1" if entry.get("archived") in ("1", "true", "yes") else "0"
    row["last_checked"] = str(row.get("last_seen") or "")
    row["is_closed"] = "1" if int(row.get("closed") or 0) else "0"
    row["archive_source"] = str(row.get("archive_source") or "")
    return row


def items_with_deadline(limit: int = 2000) -> list[dict[str, Any]]:
    """Son tarixi olan elanlar (ICS/təqvim üçün)."""
    with items_connection() as conn:
        if conn is None:
            return []
        rows = conn.execute(
            "SELECT uid, title, company, source, deadline, url, url AS source_url "
            "FROM items i WHERE COALESCE(i.deadline,'') <> '' AND "
            + VISIBLE_SQL
            + " ORDER BY i.deadline LIMIT ?",
            (int(limit),),
        ).fetchall()
    return [dict(row) for row in rows]


def query_items_page(
    kind: str = "all",
    q: str = "",
    hours: int = 0,
    only_new: bool = False,
    only_star: bool = False,
    only_status: bool = False,
    only_unread: bool = False,
    limit: int = 100,
    offset: int = 0,
    company: str = "",
    location: str = "",
    source: str = "",
    status_value: str = "",
    deadline: str = "",
    date_from: str = "",
    date_to: str = "",
    archived: bool = False,
    include_closed: bool = False,
    sort: str = "new",
    diversify: bool = True,
) -> dict[str, Any]:
    """Server-side filtr + sıralama + səhifələmə; pəsnəyi total/has_more ilə qaytarır."""
    with items_connection() as conn:
        if conn is None:
            return {"items": [], "total": 0, "limit": limit, "offset": offset, "has_more": False}
        where: list[str] = [
            "COALESCE(i.hidden,0)=0",
            "lower(COALESCE(i.title,'')) NOT LIKE '%axtarıram%'",
            "lower(COALESCE(i.title,'')) NOT LIKE '%iş axtarıram%'",
            "lower(COALESCE(i.title,'')) NOT LIKE '%işə ehtiyac%'",
            "lower(COALESCE(i.title,'')) NOT LIKE '%is axtariram%'",
        ]
        if not include_closed:
            where.append("COALESCE(i.closed,0)=0")
        args: list[Any] = []
        if kind and kind != "all":
            where.append("i.kind = ?")
            args.append(kind)
        if hours:
            ts = int((datetime.now() - timedelta(hours=hours)).timestamp())
            where.append("(i.published_ts = 0 OR i.published_ts >= ?)")
            args.append(ts)
        if company:
            where.append("lower(COALESCE(i.company,'')) = lower(?)")
            args.append(company)
        if location:
            where.append("lower(COALESCE(i.location,'')) LIKE ?")
            args.append("%" + location.lower() + "%")
        if source:
            where.append("i.source = ?")
            args.append(source)
        if date_from:
            where.append("i.published_ts > 0 AND i.published_ts >= ?")
            args.append(_date_ts(date_from))
        if date_to:
            where.append("i.published_ts > 0 AND i.published_ts < ?")
            args.append(_date_ts(date_to, end_of_day=True))
        if deadline:
            today = datetime.now().date()
            today_iso = today.isoformat()
            if deadline == "none":
                where.append("COALESCE(i.deadline,'') = ''")
            elif deadline == "expired":
                where.append("COALESCE(i.deadline,'') <> '' AND substr(i.deadline,1,10) < ?")
                args.append(today_iso)
            elif deadline in ("7", "30"):
                limit_iso = (today + timedelta(days=int(deadline))).isoformat()
                where.append(
                    "COALESCE(i.deadline,'') <> '' AND substr(i.deadline,1,10) >= ? "
                    "AND substr(i.deadline,1,10) <= ?"
                )
                args.extend([today_iso, limit_iso])
        if only_new:
            where.append("i.is_new = 1")
        q = (q or "").strip()
        fts_used = False
        if q:
            fts_text = _fts_query(q)
            if fts_text and _has_fts(conn):
                where.append("i.uid IN (SELECT uid FROM items_fts WHERE items_fts MATCH ?)")
                args.append(fts_text)
                fts_used = True
            else:
                like = "%" + q.lower() + "%"
                where.append(
                    "(lower(i.title) LIKE ? OR lower(i.company) LIKE ? OR lower(i.tags) LIKE ? "
                    "OR lower(i.source) LIKE ? OR lower(COALESCE(i.description,'')) LIKE ?)"
                )
                args.extend([like] * 5)
        sql = (
            "SELECT i.*, COALESCE(s1.value,'0') AS star, "
            "COALESCE(s2.value,'0') AS is_read FROM items i "
            "LEFT JOIN state s1 ON s1.uid=i.uid AND s1.field='star' "
            "LEFT JOIN state s2 ON s2.uid=i.uid AND s2.field='read' "
        )
        if where:
            sql += "WHERE " + " AND ".join(where) + " "
        if sort == "score":
            sql += "ORDER BY i.score DESC, i.published_ts DESC, i.first_seen DESC"
        elif sort == "oldest":
            sql += "ORDER BY i.published_ts ASC, i.first_seen ASC"
        else:
            sql += "ORDER BY i.published_ts DESC, i.first_seen DESC"
        try:
            rows = [dict(row) for row in conn.execute(sql, args).fetchall()]
        except Exception:  # noqa: BLE001 - FTS sintaksis xətası -> LIKE fallback
            if not fts_used:
                raise
            like = "%" + q.lower() + "%"
            fallback_sql = (
                "SELECT i.*, COALESCE(s1.value,'0') AS star, "
                "COALESCE(s2.value,'0') AS is_read FROM items i "
                "LEFT JOIN state s1 ON s1.uid=i.uid AND s1.field='star' "
                "LEFT JOIN state s2 ON s2.uid=i.uid AND s2.field='read' WHERE "
                "(lower(i.title) LIKE ? OR lower(i.company) LIKE ? OR lower(i.tags) LIKE ? "
                "OR lower(i.source) LIKE ? OR lower(COALESCE(i.description,'')) LIKE ?) "
                + (
                    "AND " + " AND ".join(w for w in where if "items_fts" not in w)
                    if any("items_fts" not in w for w in where)
                    else ""
                )
                + " ORDER BY i.published_ts DESC, i.first_seen DESC"
            )
            fallback_args = [like] * 5 + [
                a for w, a in zip(where, args, strict=False) if "items_fts" not in w
            ]
            rows = [dict(row) for row in conn.execute(fallback_sql, fallback_args).fetchall()]

    marks = state_service.load_state()
    out: list[dict[str, Any]] = []
    for row in rows:
        entry = marks.get(str(row.get("uid")), {})
        _apply_state(row, entry)
        if only_unread and row["is_read"] == "1":
            continue
        if only_star and row["star"] != "1":
            continue
        if only_status and not row["status"]:
            continue
        if status_value:
            wanted = status_value.lower()
            if wanted in ("none", "__none__", "null"):
                if row["status"]:
                    continue
            elif row["status"].lower() != wanted:
                continue
        is_archived = row["archived"] == "1"
        if archived and not is_archived:
            continue
        if not archived and is_archived:
            continue
        out.append(row)

    job_mode = kind in ("jobs_az", "jobs_remote")
    if job_mode and diversify and sort != "score":
        out = diversify_by_company(out)
    total = len(out)
    start = max(0, int(offset))
    items = out[start : start + int(limit)]
    return {
        "items": _enrich_match(items),
        "total": total,
        "limit": int(limit),
        "offset": start,
        "has_more": start + len(items) < total,
    }


def query_items(
    kind: str = "all",
    q: str = "",
    hours: int = 0,
    only_new: bool = False,
    only_star: bool = False,
    only_status: bool = False,
    only_unread: bool = False,
    limit: int = 100,
    offset: int = 0,
    company: str = "",
    location: str = "",
    source: str = "",
    status_value: str = "",
    deadline: str = "",
    date_from: str = "",
    date_to: str = "",
    archived: bool = False,
    include_closed: bool = False,
    sort: str = "new",
    diversify: bool = True,
) -> list[dict[str, Any]]:
    page = query_items_page(
        kind=kind,
        q=q,
        hours=hours,
        only_new=only_new,
        only_star=only_star,
        only_status=only_status,
        only_unread=only_unread,
        limit=limit,
        offset=offset,
        company=company,
        location=location,
        source=source,
        status_value=status_value,
        deadline=deadline,
        date_from=date_from,
        date_to=date_to,
        archived=archived,
        include_closed=include_closed,
        sort=sort,
        diversify=diversify,
    )
    return page["items"]


def query_items_facets(
    kind: str = "all",
    q: str = "",
    hours: int = 0,
) -> dict[str, Any]:
    """Filtr seçimləri üçün bütün bazadan unikal dəyərlər."""
    with items_connection() as conn:
        if conn is None:
            return {"companies": [], "locations": [], "sources": [], "statuses": []}
        where: list[str] = [
            "COALESCE(i.hidden,0)=0",
            "COALESCE(i.closed,0)=0",
            "i.source NOT LIKE 'Tap.az%'",
            "lower(COALESCE(i.title,'')) NOT LIKE '%axtarıram%'",
            "lower(COALESCE(i.title,'')) NOT LIKE '%iş axtarıram%'",
            "lower(COALESCE(i.title,'')) NOT LIKE '%işə ehtiyac%'",
        ]
        args: list[Any] = []
        if kind and kind != "all":
            where.append("i.kind = ?")
            args.append(kind)
        if hours:
            ts = int((datetime.now() - timedelta(hours=hours)).timestamp())
            where.append("(i.published_ts = 0 OR i.published_ts >= ?)")
            args.append(ts)
        q = (q or "").strip()
        fts_used = False
        if q:
            fts_text = _fts_query(q)
            if fts_text and _has_fts(conn):
                where.append("i.uid IN (SELECT uid FROM items_fts WHERE items_fts MATCH ?)")
                args.append(fts_text)
                fts_used = True
            else:
                like = "%" + q.lower() + "%"
                where.append(
                    "(lower(i.title) LIKE ? OR lower(i.company) LIKE ? OR lower(i.tags) LIKE ? "
                    "OR lower(i.source) LIKE ? OR lower(COALESCE(i.description,'')) LIKE ?)"
                )
                args.extend([like] * 5)
        clause = (" WHERE " + " AND ".join(where)) if where else ""
        try:
            rows = conn.execute(
                "SELECT COALESCE(company,'') company, COALESCE(location,'') location, "
                "COALESCE(source,'') source FROM items i" + clause,
                args,
            ).fetchall()
        except Exception:  # noqa: BLE001
            if not fts_used:
                raise
            rows = []
    companies = sorted(
        {
            str(r["company"]).strip()
            for r in rows
            if str(r["company"]).strip()
            and str(r["company"]).strip().lower() not in GENERIC_COMPANIES
        },
        key=str.lower,
    )
    locations = sorted(
        {str(r["location"]).strip() for r in rows if str(r["location"]).strip()}, key=str.lower
    )
    sources = sorted(
        {
            str(r["source"]).strip()
            for r in rows
            if str(r["source"]).strip()
            and not str(r["source"]).strip().lower().startswith("tap.az")
        },
        key=str.lower,
    )
    return {
        "companies": companies,
        "locations": locations,
        "sources": sources,
        "statuses": ["preparing", "cv", "reply", "interview", "offer", "no"],
    }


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
    _apply_state(item, marks)
    return _enrich_match([item])[0]


def counts() -> dict[str, dict[str, int]]:
    with items_connection() as conn:
        if conn is None:
            return {}
        out: dict[str, dict[str, int]] = {}
        for row in conn.execute(
            "SELECT kind, COUNT(*) c, SUM(is_new) nw FROM items i "
            "WHERE COALESCE(hidden,0)=0 AND COALESCE(closed,0)=0 GROUP BY kind"
        ):
            out[str(row["kind"])] = {"total": int(row["c"]), "new": int(row["nw"] or 0)}
        return out


def stats(days: int = 14) -> list[dict[str, Any]]:
    with items_connection() as conn:
        if conn is None:
            return []
        rows = conn.execute(
            "SELECT date(first_seen) d, kind, COUNT(*) c FROM items "
            "WHERE COALESCE(hidden,0)=0 AND COALESCE(closed,0)=0 "
            "AND date(first_seen) >= date('now', ?) GROUP BY d, kind ORDER BY d",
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
            "MAX(first_seen) latest FROM items WHERE COALESCE(hidden,0)=0 AND COALESCE(closed,0)=0 "
            "GROUP BY source, kind "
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
        "checked_at": int(datetime.now().timestamp()),
    }
