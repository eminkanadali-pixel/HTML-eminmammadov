"""Şirkət kataloqu servisi — rəsmi karyera portalları və saytlar."""

from __future__ import annotations

from typing import Any

from . import items as items_service

COMPANY_REGISTRY: tuple[dict[str, str], ...] = (
    {
        "id": "kapital-bank",
        "name": "Kapital Bank",
        "website": "https://www.kapitalbank.az/",
        "careers_url": "https://careers.bir.az/",
        "sector": "Bankçılıq və maliyyə",
        "city": "Bakı",
        "source": "Kapital Bank",
    },
    {
        "id": "azercell",
        "name": "Azercell",
        "website": "https://www.azercell.com/",
        "careers_url": "https://careers.digitalecosystem.az/Azercell/",
        "sector": "Telekommunikasiya",
        "city": "Bakı",
        "source": "Azercell",
    },
    {
        "id": "xalq-bank",
        "name": "Xalq Bank",
        "website": "https://www.xalqbank.az/",
        "careers_url": "https://www.xalqbank.az/en/personal/bank-en/vacancies",
        "sector": "Bankçılıq və maliyyə",
        "city": "Bakı",
        "source": "Xalq Bank",
    },
    {
        "id": "pasha-bank",
        "name": "PAŞA Bank",
        "website": "https://www.pashabank.az/",
        "careers_url": "https://careers.pashabank.az/az/page/vakansiyalar",
        "sector": "Bankçılıq və maliyyə",
        "city": "Bakı",
        "source": "PAŞA Bank",
    },
    {
        "id": "wolt",
        "name": "Wolt",
        "website": "https://wolt.com/",
        "careers_url": "https://careers.wolt.com/en/jobs",
        "sector": "Texnologiya və çatdırılma",
        "city": "Bakı",
        "source": "Wolt",
    },
)


def list_companies() -> list[dict[str, Any]]:
    stats = {str(row["source"]): row for row in items_service.source_stats(200)}
    out: list[dict[str, Any]] = []
    for company in COMPANY_REGISTRY:
        row = stats.get(company["source"], {})
        entry: dict[str, Any] = dict(company)
        entry["open_jobs"] = 0
        entry["new_jobs"] = 0
        entry["latest"] = ""
        if row and str(row.get("kind") or "").startswith("jobs"):
            entry["open_jobs"] = int(row.get("total") or 0)
            entry["new_jobs"] = int(row.get("new") or 0)
            entry["latest"] = str(row.get("latest") or "")
        out.append(entry)
    out.sort(key=lambda item: (-int(item["open_jobs"]), str(item["name"])))
    return out


def company_summary() -> dict[str, Any]:
    companies = list_companies()
    return {
        "total": len(companies),
        "open_jobs": sum(int(c["open_jobs"]) for c in companies),
        "items": companies,
    }


def company_job_stats(days: int = 90) -> dict[str, Any]:
    """Vakansiya tarixçəsi və şirkət statistikası (panel.db əsasında)."""
    from datetime import date, datetime, timedelta

    from ..db.connection import items_connection

    days = max(7, min(365, int(days or 90)))
    today = date.today()
    since_date = (today - timedelta(days=days)).isoformat()
    since_ts = int((datetime.now() - timedelta(days=days)).timestamp())
    with items_connection() as conn:
        if conn is None:
            rows: list[dict[str, Any]] = []
        else:
            rows = [
                dict(row)
                for row in conn.execute(
                    "SELECT uid, title, COALESCE(company,'') company, "
                    "COALESCE(source,'') source, COALESCE(location,'') location, "
                    "COALESCE(published,'') published, published_ts, "
                    "COALESCE(first_seen,'') first_seen, COALESCE(deadline,'') deadline, "
                    "COALESCE(url,'') url FROM items WHERE kind LIKE 'jobs%'"
                ).fetchall()
            ]
    registry_by_source = {company["source"]: company for company in COMPANY_REGISTRY}
    stats: dict[str, dict[str, Any]] = {}
    history_map: dict[tuple[str, str], int] = {}
    recent_jobs: list[dict[str, Any]] = []
    for row in rows:
        name = (
            str(row.get("company") or "").strip()
            or str(row.get("source") or "").strip()
            or "Naməlum"
        )
        published = str(row.get("published") or "")
        first_seen = str(row.get("first_seen") or "")
        when = published or first_seen
        day = when[:10] if len(when) >= 10 else ""
        ts = int(row.get("published_ts") or 0)
        entry = stats.setdefault(
            name,
            {
                "name": name,
                "source": str(row.get("source") or ""),
                "sector": "",
                "city": "",
                "total_jobs": 0,
                "recent_jobs": 0,
                "active_days": set(),
                "first_at": "",
                "last_at": "",
                "history": {},
            },
        )
        entry["total_jobs"] += 1
        if ts >= since_ts or (day and day >= since_date):
            entry["recent_jobs"] += 1
        if day:
            entry["active_days"].add(day)
            history_map[(day, name)] = history_map.get((day, name), 0) + 1
            entry["history"][day] = entry["history"].get(day, 0) + 1
            if not entry["first_at"] or day < entry["first_at"]:
                entry["first_at"] = day
            if not entry["last_at"] or day > entry["last_at"]:
                entry["last_at"] = day
        meta = registry_by_source.get(str(row.get("source") or "")) or registry_by_source.get(name)
        if meta:
            entry["sector"] = meta.get("sector", "") or entry["sector"]
            entry["city"] = meta.get("city", "") or entry["city"]
            entry["careers_url"] = meta.get("careers_url", "")
            entry["website"] = meta.get("website", "")
        if ts >= since_ts or (day and day >= since_date):
            recent_jobs.append(
                {
                    "uid": row["uid"],
                    "title": row["title"],
                    "company": name,
                    "source": row.get("source", ""),
                    "location": row.get("location", ""),
                    "published": published or first_seen,
                    "deadline": row.get("deadline", ""),
                    "url": row.get("url", ""),
                }
            )
    company_rows: list[dict[str, Any]] = []
    for entry in stats.values():
        history = entry.pop("history")
        active_days = entry.pop("active_days")
        entry["active_days"] = len(active_days)
        entry["daily"] = [
            {"date": day, "count": count}
            for day, count in sorted(history.items(), reverse=True)[:30]
        ]
        company_rows.append(entry)
    company_rows.sort(key=lambda item: (-int(item["total_jobs"]), str(item["name"]).lower()))
    recent_jobs.sort(key=lambda item: str(item.get("published") or ""), reverse=True)
    history = [
        {"date": day, "company": company, "count": count}
        for (day, company), count in sorted(history_map.items(), key=lambda kv: kv[0], reverse=True)
        if day >= since_date
    ][:400]
    return {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "days": days,
        "since": since_date,
        "total_companies": len(company_rows),
        "total_jobs": len(rows),
        "recent_total": sum(int(row["recent_jobs"]) for row in company_rows),
        "companies": company_rows,
        "history": history,
        "recent_jobs": recent_jobs[:120],
    }
