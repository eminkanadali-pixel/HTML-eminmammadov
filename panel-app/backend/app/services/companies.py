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
    {
        "id": "tap-az",
        "name": "Tap.az",
        "website": "https://tap.az/",
        "careers_url": "https://tap.az/elanlar/is-elanlari",
        "sector": "Elan platforması",
        "city": "Bakı",
        "source": "Tap.az",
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
