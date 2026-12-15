"""Gündəlik xülasə — AI-sız, real bazadan hesablanan məlumat."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from ..db.connection import items_connection
from . import deadline_alerts, source_health
from . import items as items_service
from . import settings as settings_service

GENERIC_COMPANIES = ("fərdi işəgötürən", "tap.az işəgötürən", "gizli", "confidential")


def daily_summary() -> dict[str, Any]:
    today = date.today()
    today_iso = today.isoformat()
    new_today = 0
    top_companies: list[dict[str, Any]] = []
    with items_connection() as conn:
        if conn is not None:
            row = conn.execute(
                "SELECT COUNT(*) FROM items WHERE substr(COALESCE(first_seen,''),1,10)=? "
                "AND COALESCE(hidden,0)=0 AND COALESCE(closed,0)=0",
                (today_iso,),
            ).fetchone()
            new_today = int(row[0] if row else 0)
            rows = conn.execute(
                "SELECT COALESCE(NULLIF(TRIM(company),''), source) AS company, COUNT(*) AS c "
                "FROM items WHERE substr(COALESCE(first_seen,''),1,10)=? "
                "AND kind LIKE 'jobs%' AND COALESCE(hidden,0)=0 AND COALESCE(closed,0)=0 "
                "GROUP BY COALESCE(NULLIF(TRIM(company),''), source) ORDER BY c DESC LIMIT 20",
                (today_iso,),
            ).fetchall()
            for r in rows:
                name = str(r["company"] or "").strip()
                if not name or name.lower() in GENERIC_COMPANIES:
                    continue
                top_companies.append({"company": name, "count": int(r["c"] or 0)})
                if len(top_companies) >= 5:
                    break
    # Yaxın 7 gündə son tarixlər (imkanlar + elanlar)
    deadlines: list[dict[str, Any]] = []
    try:
        rows = deadline_alerts._collect(today)
    except Exception:  # noqa: BLE001
        rows = []
    seen: set[str] = set()
    for row in sorted(rows, key=lambda r: (r.get("days_left", 99), r.get("title", ""))):
        key = f"{row.get('source_kind')}:{row.get('uid')}"
        if key in seen:
            continue
        seen.add(key)
        if 0 <= int(row.get("days_left") or 0) <= 7:
            deadlines.append(
                {
                    "title": row.get("title", ""),
                    "org": row.get("org", ""),
                    "deadline": row.get("deadline", ""),
                    "days_left": int(row.get("days_left") or 0),
                    "url": row.get("url", ""),
                    "kind": row.get("source_kind", ""),
                }
            )
        if len(deadlines) >= 8:
            break
    # Üstünlük sözlərinə uyğun ən yaxşı 5 elan
    cfg = settings_service.get_notify_settings()
    boost = [str(w).strip().lower() for w in (cfg.get("boost_keywords") or []) if str(w).strip()]
    blacklist = [
        str(w).strip().lower() for w in (cfg.get("blacklist_keywords") or []) if str(w).strip()
    ]
    top_boosted: list[dict[str, Any]] = []
    if boost:
        pool = items_service.query_items_page(kind="all", limit=1000, diversify=False)["items"]
        ranked = []
        for row in pool:
            company = str(row.get("company") or "").strip()
            if company.lower() in GENERIC_COMPANIES:
                continue
            blob = " ".join(
                [str(row.get("title") or ""), company, str(row.get("tags") or "")]
            ).lower()
            if any(w in blob for w in blacklist):
                continue
            hits = [w for w in boost if w in blob]
            if hits:
                item = dict(row)
                item["rule_reasons"] = [f"üstünlük sözü: {w}" for w in hits[:3]]
                ranked.append((len(hits), int(row.get("published_ts") or 0), item))
        ranked.sort(key=lambda e: (e[0], e[1]), reverse=True)
        top_boosted = [e[2] for e in ranked[:5]]
    # Mənbə xətaları (aktiv registr mənbələri arasında)
    health = source_health.source_health()
    source_errors = [
        {
            "source": row["source"],
            "type": row.get("source_type", "news"),
            "error": row.get("last_error", "")[:160],
            "last_success": row.get("last_success", ""),
        }
        for row in health.get("items", [])
        if row.get("status") == "error"
    ][:12]
    return {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "date": today_iso,
        "new_today": new_today,
        "top_companies": top_companies,
        "upcoming_deadlines": deadlines,
        "top_boosted": top_boosted,
        "boost_keywords": boost,
        "source_errors": source_errors,
        "source_error_count": int(health.get("failing") or 0),
    }
